import io
import logging
import os
import re
import tempfile
from dataclasses import dataclass
from typing import List, Tuple

import cv2
import numpy as np
import pytesseract
from pdf2image import convert_from_path
from pdfminer.high_level import extract_text


LOGGER = logging.getLogger(__name__)


@dataclass
class OCRConfig:
    dpi: int = 300
    lang: str = "eng"
    min_native_text_chars: int = 30
    tesseract_cmd: str | None = None


@dataclass
class OCRResult:
    text: str
    source: str
    page_count: int


class OCRPipeline:
    """PDF text extraction pipeline for native and scanned documents."""

    def __init__(self, config: OCRConfig | None = None):
        self.config = config or OCRConfig()
        if self.config.tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = self.config.tesseract_cmd

    def pdf_has_extractable_text(self, pdf_bytes: bytes) -> Tuple[bool, int]:
        """Detect whether a PDF already contains extractable text."""
        try:
            text = extract_text(io.BytesIO(pdf_bytes))
        except Exception as exc:
            LOGGER.warning("event=pdf_text_detection_failed error=%s", str(exc))
            return False, 0

        normalized = self._normalize_text(text)
        has_text = len(normalized) >= self.config.min_native_text_chars
        page_guess = max(1, normalized.count("\f"))
        LOGGER.info(
            "event=pdf_text_detection has_text=%s text_len=%d",
            has_text,
            len(normalized),
        )
        return has_text, page_guess

    def extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        """
        Extract text from PDF.
        - If native text is available, use pdfminer.
        - Otherwise run OCR using pdf2image + OpenCV + Tesseract.
        """
        result = self.extract_text_with_metadata(pdf_bytes)
        return result.text

    def extract_text_with_metadata(self, pdf_bytes: bytes) -> OCRResult:
        has_native_text, page_guess = self.pdf_has_extractable_text(pdf_bytes)
        if has_native_text:
            text = extract_text(io.BytesIO(pdf_bytes))
            normalized = self._normalize_text(text)
            LOGGER.info("event=native_pdf_text_extracted text_len=%d", len(normalized))
            return OCRResult(text=normalized, source="native_pdf", page_count=page_guess)

        LOGGER.info("event=ocr_started reason=scanned_pdf_or_no_native_text")
        pages_text = self._run_ocr(pdf_bytes)
        normalized = self._normalize_text("\n".join(pages_text))
        LOGGER.info("event=ocr_completed text_len=%d", len(normalized))
        return OCRResult(text=normalized, source="ocr", page_count=len(pages_text))

    def _run_ocr(self, pdf_bytes: bytes) -> List[str]:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_pdf:
            tmp_pdf.write(pdf_bytes)
            temp_pdf_path = tmp_pdf.name

        try:
            poppler_path = os.getenv("POPPLER_PATH")
            images = convert_from_path(
                temp_pdf_path,
                dpi=self.config.dpi,
                poppler_path=poppler_path,
            )
            page_texts: List[str] = []
            for page_index, image in enumerate(images):
                processed = self._preprocess_image(np.array(image))
                text = pytesseract.image_to_string(processed, lang=self.config.lang)
                page_texts.append(text)
                LOGGER.info(
                    "event=ocr_page_processed page=%d text_len=%d",
                    page_index + 1,
                    len(text),
                )
            return page_texts
        finally:
            try:
                os.unlink(temp_pdf_path)
            except OSError:
                LOGGER.warning("event=temp_pdf_cleanup_failed path=%s", temp_pdf_path)

    @staticmethod
    def _preprocess_image(image: np.ndarray) -> np.ndarray:
        """Improve OCR quality by denoising and binarizing."""
        if image.ndim == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image

        denoised = cv2.medianBlur(gray, 3)
        _, thresh = cv2.threshold(
            denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        return thresh

    @staticmethod
    def _normalize_text(text: str) -> str:
        text = re.sub(r"\r\n?", "\n", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()
