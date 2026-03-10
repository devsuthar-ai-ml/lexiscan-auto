import os
from dataclasses import dataclass


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class AppSettings:
    app_name: str = "LexiScan Auto - Legal Contract Entity Extractor"
    app_version: str = "1.1.0"
    log_level: str = "INFO"
    log_json: bool = False
    model_root: str = "models"
    model_version: str | None = None
    max_upload_size_mb: int = 25
    termination_min_length: int = 25
    ocr_dpi: int = 300
    ocr_lang: str = "eng"
    ocr_min_native_text_chars: int = 30
    tesseract_cmd: str | None = None

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024

    @classmethod
    def from_env(cls) -> "AppSettings":
        return cls(
            app_name=os.getenv("APP_NAME", cls.app_name),
            app_version=os.getenv("APP_VERSION", cls.app_version),
            log_level=os.getenv("LOG_LEVEL", cls.log_level).upper(),
            log_json=_env_bool("LOG_JSON", cls.log_json),
            model_root=os.getenv("MODEL_ROOT", cls.model_root),
            model_version=os.getenv("MODEL_VERSION", None),
            max_upload_size_mb=_env_int("MAX_UPLOAD_SIZE_MB", cls.max_upload_size_mb),
            termination_min_length=_env_int(
                "TERMINATION_MIN_LENGTH",
                cls.termination_min_length,
            ),
            ocr_dpi=_env_int("OCR_DPI", cls.ocr_dpi),
            ocr_lang=os.getenv("OCR_LANG", cls.ocr_lang),
            ocr_min_native_text_chars=_env_int(
                "OCR_MIN_NATIVE_TEXT_CHARS",
                cls.ocr_min_native_text_chars,
            ),
            tesseract_cmd=os.getenv("TESSERACT_CMD"),
        )

