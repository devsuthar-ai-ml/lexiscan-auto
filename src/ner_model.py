import logging
import re
from pathlib import Path
from typing import Dict, List, Optional

import spacy


LOGGER = logging.getLogger(__name__)

SUPPORTED_LABELS = {
    "PARTY_NAME",
    "DATE",
    "AMOUNT",
    "TERMINATION_CLAUSE",
}


class LegalNERModel:
    """spaCy-based NER wrapper with model versioning and fallback rules."""

    def __init__(
        self,
        model_root: str | Path = "models",
        model_version: Optional[str] = None,
    ):
        self.model_root = Path(model_root)
        self.model_version = model_version
        self.model_loaded = False
        self.fallback_mode = False
        self.loaded_model_path: Optional[Path] = None
        self.nlp = self._load_model()

    def predict(self, text: str) -> List[Dict]:
        doc = self.nlp(text)
        entities: List[Dict] = []

        for ent in doc.ents:
            if ent.label_ in SUPPORTED_LABELS:
                entities.append(
                    {
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "label": ent.label_,
                        "text": ent.text,
                    }
                )

        # Add lightweight regex backup entities for robustness.
        entities.extend(self._regex_backfill(text, entities))
        deduped = self._dedupe_entities(entities)
        LOGGER.info("event=ner_inference_completed entity_count=%d", len(deduped))
        return deduped

    def _load_model(self):
        model_path = self._resolve_model_path()
        if model_path:
            try:
                LOGGER.info("event=model_load_start path=%s", str(model_path))
                nlp = spacy.load(model_path)
                LOGGER.info("event=model_load_success path=%s", str(model_path))
                self.model_loaded = True
                self.fallback_mode = False
                self.loaded_model_path = model_path
                return nlp
            except Exception as exc:
                LOGGER.error("event=model_load_failed path=%s error=%s", model_path, exc)

        LOGGER.warning("event=model_fallback_using_rules")
        self.model_loaded = False
        self.fallback_mode = True
        self.loaded_model_path = None
        return self._build_fallback_pipeline()

    def _resolve_model_path(self) -> Optional[Path]:
        if not self.model_root.exists():
            return None

        if self.model_version:
            candidate = self.model_root / self.model_version
            return candidate if candidate.exists() else None

        candidates = [
            path
            for path in self.model_root.iterdir()
            if path.is_dir() and (path / "meta.json").exists()
        ]
        if not candidates:
            return None
        return sorted(candidates, key=lambda p: p.stat().st_mtime, reverse=True)[0]

    @staticmethod
    def _build_fallback_pipeline():
        """
        Fallback inference path so API remains functional before training.
        This is not a replacement for a trained transformer model.
        """
        nlp = spacy.blank("en")
        ruler = nlp.add_pipe("entity_ruler")
        patterns = [
            {"label": "AMOUNT", "pattern": [{"TEXT": {"REGEX": r"^[\$\u20ac\u00a3\u20b9]\d"}}]},
            {
                "label": "DATE",
                "pattern": [
                    {"TEXT": {"REGEX": r"^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*$"}}
                ],
            },
            {"label": "TERMINATION_CLAUSE", "pattern": "termination clause"},
            {"label": "TERMINATION_CLAUSE", "pattern": "right to terminate"},
        ]
        ruler.add_patterns(patterns)
        return nlp

    @staticmethod
    def _regex_backfill(text: str, entities: List[Dict]) -> List[Dict]:
        existing_ranges = {(ent["start"], ent["end"], ent["label"]) for ent in entities}
        out: List[Dict] = []

        for match in re.finditer(r"[\$\u20ac\u00a3\u20b9]\s?\d[\d,]*(?:\.\d{2})?", text):
            item = (match.start(), match.end(), "AMOUNT")
            if item not in existing_ranges:
                out.append(
                    {
                        "start": match.start(),
                        "end": match.end(),
                        "label": "AMOUNT",
                        "text": match.group(0),
                    }
                )

        for match in re.finditer(
            r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
            r"Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
            r"\s+\d{1,2},?\s+\d{4}\b",
            text,
        ):
            item = (match.start(), match.end(), "DATE")
            if item not in existing_ranges:
                out.append(
                    {
                        "start": match.start(),
                        "end": match.end(),
                        "label": "DATE",
                        "text": match.group(0),
                    }
                )

        # Capture long clauses with termination language.
        for match in re.finditer(
            r"([^.]{0,80}\b(?:termination|terminate|terminated)\b[^.]{0,220}\.)",
            text,
            flags=re.IGNORECASE,
        ):
            clause = match.group(1).strip()
            if len(clause) < 25:
                continue
            item = (match.start(1), match.end(1), "TERMINATION_CLAUSE")
            if item not in existing_ranges:
                out.append(
                    {
                        "start": match.start(1),
                        "end": match.end(1),
                        "label": "TERMINATION_CLAUSE",
                        "text": clause,
                    }
                )

        # Very rough party extraction: proper-case organization spans.
        party_pattern = re.compile(
            r"\b([A-Z][A-Za-z0-9&,\.\-]*(?:\s+[A-Z][A-Za-z0-9&,\.\-]*){0,5}\s+"
            r"(?:Corp|Corporation|Ltd|Limited|LLC|Inc|Bank|Company|Partners))\b"
        )
        for match in party_pattern.finditer(text):
            item = (match.start(1), match.end(1), "PARTY_NAME")
            if item not in existing_ranges:
                out.append(
                    {
                        "start": match.start(1),
                        "end": match.end(1),
                        "label": "PARTY_NAME",
                        "text": match.group(1),
                    }
                )

        return out

    @staticmethod
    def _dedupe_entities(entities: List[Dict]) -> List[Dict]:
        seen = set()
        result = []
        for ent in sorted(entities, key=lambda x: (x["start"], x["end"], x["label"])):
            key = (ent["start"], ent["end"], ent["label"], ent["text"])
            if key in seen:
                continue
            seen.add(key)
            result.append(ent)
        return result

    def model_info(self) -> Dict:
        return {
            "model_loaded": self.model_loaded,
            "fallback_mode": self.fallback_mode,
            "model_path": str(self.loaded_model_path) if self.loaded_model_path else None,
        }
