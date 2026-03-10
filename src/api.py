import logging
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from src.config import AppSettings
from src.logging_utils import configure_logging
from src.ner_model import LegalNERModel
from src.ocr_pipeline import OCRConfig, OCRPipeline
from src.post_processing import EntityPostProcessor
from src.schemas import ExtractionResponse, HealthResponse, ModelInfoResponse
from src.service import ExtractionService
from src.system_checks import dependency_status


SETTINGS = AppSettings.from_env()
configure_logging(SETTINGS)
LOGGER = logging.getLogger("lexiscan.api")

app = FastAPI(
    title=SETTINGS.app_name,
    version=SETTINGS.app_version,
    description="OCR + NER service for legal contract intelligence.",
)
WEB_ROOT = Path(__file__).resolve().parent / "web"


@lru_cache(maxsize=1)
def get_ocr_pipeline() -> OCRPipeline:
    return OCRPipeline(
        OCRConfig(
            dpi=SETTINGS.ocr_dpi,
            lang=SETTINGS.ocr_lang,
            min_native_text_chars=SETTINGS.ocr_min_native_text_chars,
            tesseract_cmd=SETTINGS.tesseract_cmd,
        )
    )


@lru_cache(maxsize=1)
def get_ner_model() -> LegalNERModel:
    return LegalNERModel(
        model_root=SETTINGS.model_root,
        model_version=SETTINGS.model_version,
    )


@lru_cache(maxsize=1)
def get_post_processor() -> EntityPostProcessor:
    return EntityPostProcessor(termination_min_length=SETTINGS.termination_min_length)


@lru_cache(maxsize=1)
def get_extraction_service() -> ExtractionService:
    return ExtractionService(
        ocr_pipeline=get_ocr_pipeline(),
        ner_model=get_ner_model(),
        post_processor=get_post_processor(),
    )


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="lexiscan-auto",
        version=SETTINGS.app_version,
        dependencies=dependency_status(),
    )


@app.get("/model/info", response_model=ModelInfoResponse)
def model_info() -> ModelInfoResponse:
    return ModelInfoResponse(**get_ner_model().model_info())


@app.get("/")
def web_ui() -> FileResponse:
    index_path = WEB_ROOT / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Web UI not found")
    return FileResponse(index_path)


@app.post(
    "/extract",
    response_model=ExtractionResponse,
    responses={
        400: {"description": "Invalid input file"},
        413: {"description": "File too large"},
        422: {"description": "Text extraction failed"},
        500: {"description": "Internal server error"},
    },
)
async def extract_entities(file: UploadFile = File(...)) -> ExtractionResponse:
    filename = file.filename or "uploaded.pdf"
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    allowed_types = {"application/pdf", "application/octet-stream", None}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="Invalid content type for PDF upload")

    try:
        payload = await file.read()
        if not payload:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")
        if len(payload) > SETTINGS.max_upload_size_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"File is too large. Max size is {SETTINGS.max_upload_size_mb}MB",
            )

        LOGGER.info(
            "event=pdf_upload filename=%s size_bytes=%d content_type=%s",
            filename,
            len(payload),
            file.content_type,
        )

        response_data = get_extraction_service().extract_from_pdf(
            payload, filename=filename
        )
        return ExtractionResponse(**response_data)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        LOGGER.exception("event=extract_error filename=%s error=%s", filename, exc)
        raise HTTPException(status_code=500, detail="Internal server error") from exc
