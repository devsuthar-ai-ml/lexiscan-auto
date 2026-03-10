import logging
from typing import Dict

from src.ner_model import LegalNERModel
from src.ocr_pipeline import OCRPipeline
from src.post_processing import EntityPostProcessor


LOGGER = logging.getLogger(__name__)


class ExtractionService:
    """Orchestrates OCR -> NER -> post-processing for a single document."""

    def __init__(
        self,
        ocr_pipeline: OCRPipeline,
        ner_model: LegalNERModel,
        post_processor: EntityPostProcessor,
    ):
        self.ocr_pipeline = ocr_pipeline
        self.ner_model = ner_model
        self.post_processor = post_processor

    def extract_from_pdf(self, pdf_bytes: bytes, filename: str) -> Dict:
        ocr_result = self.ocr_pipeline.extract_text_with_metadata(pdf_bytes)
        if not ocr_result.text:
            raise ValueError("No text extracted from PDF")

        entities = self.ner_model.predict(ocr_result.text)
        processed = self.post_processor.process(entities)

        processed["metadata"] = {
            "filename": filename,
            "text_source": ocr_result.source,
            "page_count": ocr_result.page_count,
            "text_length": len(ocr_result.text),
            "raw_entity_count": len(entities),
        }
        LOGGER.info(
            "event=service_extraction_completed filename=%s source=%s entities=%d",
            filename,
            ocr_result.source,
            len(entities),
        )
        return processed

