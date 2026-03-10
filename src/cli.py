import argparse
import json
from pathlib import Path

from src.config import AppSettings
from src.logging_utils import configure_logging
from src.ner_model import LegalNERModel
from src.ocr_pipeline import OCRConfig, OCRPipeline
from src.post_processing import EntityPostProcessor
from src.service import ExtractionService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run LexiScan extraction from CLI.")
    parser.add_argument("--input-pdf", required=True, help="Path to input PDF contract")
    parser.add_argument("--output-json", required=False, help="Optional output JSON path")
    return parser.parse_args()


def main() -> None:
    settings = AppSettings.from_env()
    configure_logging(settings)
    args = parse_args()

    input_path = Path(args.input_pdf)
    if not input_path.exists():
        raise FileNotFoundError(f"Input PDF not found: {input_path}")

    payload = input_path.read_bytes()
    service = ExtractionService(
        ocr_pipeline=OCRPipeline(
            OCRConfig(
                dpi=settings.ocr_dpi,
                lang=settings.ocr_lang,
                min_native_text_chars=settings.ocr_min_native_text_chars,
                tesseract_cmd=settings.tesseract_cmd,
            )
        ),
        ner_model=LegalNERModel(
            model_root=settings.model_root,
            model_version=settings.model_version,
        ),
        post_processor=EntityPostProcessor(
            termination_min_length=settings.termination_min_length
        ),
    )
    result = service.extract_from_pdf(payload, filename=input_path.name)
    rendered = json.dumps(result, indent=2)
    print(rendered)

    if args.output_json:
        output_path = Path(args.output_json)
        output_path.write_text(rendered, encoding="utf-8")


if __name__ == "__main__":
    main()

