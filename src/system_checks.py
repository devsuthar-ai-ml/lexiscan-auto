import shutil
from typing import Dict

import pytesseract


def dependency_status() -> Dict[str, str]:
    status: Dict[str, str] = {}

    try:
        _ = pytesseract.get_tesseract_version()
        status["tesseract"] = "available"
    except Exception:
        status["tesseract"] = "missing_or_unconfigured"

    poppler_path = shutil.which("pdftoppm")
    status["poppler"] = "available" if poppler_path else "missing_or_unconfigured"
    return status

