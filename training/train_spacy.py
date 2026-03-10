import argparse
import json
import logging
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, List, Tuple

import spacy
from spacy.scorer import Scorer
from spacy.training import Example
from spacy.util import compounding, minibatch


LOGGER = logging.getLogger("lexiscan.training")

LABELS = ["PARTY_NAME", "DATE", "AMOUNT", "TERMINATION_CLAUSE"]


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train spaCy NER for LexiScan Auto")
    parser.add_argument("--dataset-path", required=True, help="Path to Doccano JSON/JSONL")
    parser.add_argument("--output-dir", default="models", help="Model root directory")
    parser.add_argument(
        "--base-model",
        default="en_core_web_trf",
        help="spaCy model name or path (transformer model recommended)",
    )
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--dropout", type=float, default=0.2)
    parser.add_argument("--batch-start", type=float, default=4.0)
    parser.add_argument("--batch-end", type=float, default=32.0)
    parser.add_argument("--batch-compound", type=float, default=1.5)
    parser.add_argument("--eval-split", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def read_dataset(path: Path) -> List[Tuple[str, dict]]:
    if path.suffix.lower() == ".jsonl":
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    elif path.suffix.lower() == ".json":
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            rows = payload.get("data", [])
        else:
            rows = payload
    else:
        raise ValueError("Unsupported dataset format. Use .json or .jsonl")

    dataset: List[Tuple[str, dict]] = []
    for idx, row in enumerate(rows):
        text = row.get("text", "")
        if not text:
            continue

        ents = _extract_entities_from_row(row)
        if not ents:
            continue
        dataset.append((text, {"entities": ents}))

        if idx > 0 and idx % 1000 == 0:
            LOGGER.info("event=dataset_parsing_progress rows=%d", idx)

    if not dataset:
        raise ValueError("No valid training samples were parsed from dataset")
    return dataset


def _extract_entities_from_row(row: dict) -> List[Tuple[int, int, str]]:
    entities: List[Tuple[int, int, str]] = []

    # Common Doccano exports:
    # 1) {"labels": [[start, end, label], ...]}
    # 2) {"entities": [[start, end, label], ...]}
    # 3) {"annotations": [{"start_offset":..., "end_offset":..., "label":"..."}]}
    label_rows: Iterable = row.get("labels") or row.get("entities") or []
    for item in label_rows:
        if isinstance(item, list) and len(item) >= 3:
            start, end, label = item[0], item[1], item[2]
            if label in LABELS:
                entities.append((int(start), int(end), str(label)))

    annotation_rows = row.get("annotations") or []
    for item in annotation_rows:
        if not isinstance(item, dict):
            continue
        start = item.get("start_offset")
        end = item.get("end_offset")
        label = item.get("label")
        if start is None or end is None or not label:
            continue
        # Some exports have label list.
        if isinstance(label, list):
            for label_value in label:
                if label_value in LABELS:
                    entities.append((int(start), int(end), str(label_value)))
        elif label in LABELS:
            entities.append((int(start), int(end), str(label)))

    # Remove duplicates while preserving order.
    seen = set()
    deduped: List[Tuple[int, int, str]] = []
    for ent in entities:
        if ent in seen:
            continue
        seen.add(ent)
        deduped.append(ent)
    return deduped


def create_train_eval_split(
    dataset: List[Tuple[str, dict]],
    eval_split: float,
    seed: int,
) -> Tuple[List[Tuple[str, dict]], List[Tuple[str, dict]]]:
    random.seed(seed)
    random.shuffle(dataset)
    eval_size = max(1, int(len(dataset) * eval_split))
    eval_data = dataset[:eval_size]
    train_data = dataset[eval_size:]
    if not train_data:
        raise ValueError("Training split is empty. Provide more data or reduce eval split.")
    return train_data, eval_data


def build_nlp(base_model: str):
    try:
        nlp = spacy.load(base_model)
        LOGGER.info("event=base_model_loaded base_model=%s", base_model)
    except Exception:
        LOGGER.warning(
            "event=base_model_unavailable base_model=%s fallback=spacy.blank('en')",
            base_model,
        )
        nlp = spacy.blank("en")

    # Add transformer pipe when possible for transfer learning context.
    if "transformer" not in nlp.pipe_names:
        try:
            nlp.add_pipe("transformer", first=True)
            LOGGER.info("event=transformer_pipe_added")
        except Exception as exc:
            LOGGER.warning("event=transformer_pipe_not_added error=%s", exc)

    if "ner" not in nlp.pipe_names:
        nlp.add_pipe("ner", last=True)
    ner = nlp.get_pipe("ner")
    for label in LABELS:
        ner.add_label(label)
    return nlp


def make_examples(nlp, data: List[Tuple[str, dict]]) -> List[Example]:
    examples: List[Example] = []
    for text, annotations in data:
        doc = nlp.make_doc(text)
        examples.append(Example.from_dict(doc, annotations))
    return examples


def train_model(
    nlp,
    train_data: List[Tuple[str, dict]],
    epochs: int,
    dropout: float,
    batch_start: float,
    batch_end: float,
    batch_compound: float,
) -> None:
    examples = make_examples(nlp, train_data)
    unaffected = [p for p in nlp.pipe_names if p not in {"transformer", "ner"}]
    with nlp.disable_pipes(*unaffected):
        optimizer = nlp.initialize(get_examples=lambda: examples)
        for epoch in range(epochs):
            random.shuffle(examples)
            losses = {}
            batches = minibatch(
                examples,
                size=compounding(batch_start, batch_end, batch_compound),
            )
            for batch in batches:
                nlp.update(batch, sgd=optimizer, drop=dropout, losses=losses)
            LOGGER.info(
                "event=training_epoch_complete epoch=%d losses=%s",
                epoch + 1,
                losses,
            )


def evaluate_model(nlp, eval_data: List[Tuple[str, dict]]) -> dict:
    examples: List[Example] = []
    for text, annotations in eval_data:
        gold_example = Example.from_dict(nlp.make_doc(text), annotations)
        pred_doc = nlp(text)
        examples.append(Example(pred_doc, gold_example.reference))
    scorer = Scorer()
    scores = scorer.score(examples)
    ents_f = scores.get("ents_f", 0.0)
    ents_p = scores.get("ents_p", 0.0)
    ents_r = scores.get("ents_r", 0.0)
    LOGGER.info(
        "event=evaluation_complete ents_f=%.4f ents_p=%.4f ents_r=%.4f",
        ents_f,
        ents_p,
        ents_r,
    )
    return {
        "ents_f1": ents_f,
        "ents_precision": ents_p,
        "ents_recall": ents_r,
        "full_scores": scores,
    }


def save_model_and_metrics(nlp, metrics: dict, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    version = datetime.now(timezone.utc).strftime("version-%Y%m%d-%H%M%S")
    model_path = output_dir / version
    nlp.to_disk(model_path)
    (model_path / "metrics.json").write_text(
        json.dumps(metrics, indent=2, default=float),
        encoding="utf-8",
    )
    LOGGER.info("event=model_saved model_path=%s", model_path)
    return model_path


def main() -> None:
    configure_logging()
    args = parse_args()

    dataset_path = Path(args.dataset_path)
    output_dir = Path(args.output_dir)

    dataset = read_dataset(dataset_path)
    LOGGER.info("event=dataset_loaded samples=%d", len(dataset))

    train_data, eval_data = create_train_eval_split(
        dataset,
        eval_split=args.eval_split,
        seed=args.seed,
    )
    LOGGER.info(
        "event=dataset_split train_samples=%d eval_samples=%d",
        len(train_data),
        len(eval_data),
    )

    nlp = build_nlp(args.base_model)
    train_model(
        nlp=nlp,
        train_data=train_data,
        epochs=args.epochs,
        dropout=args.dropout,
        batch_start=args.batch_start,
        batch_end=args.batch_end,
        batch_compound=args.batch_compound,
    )
    metrics = evaluate_model(nlp, eval_data)
    save_model_and_metrics(nlp, metrics, output_dir=output_dir)


if __name__ == "__main__":
    main()
