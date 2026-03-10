from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class ExtractionResponse(BaseModel):
    party_names: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    amounts: List[str] = Field(default_factory=list)
    termination_clauses: List[str] = Field(default_factory=list)
    metadata: Optional[Dict] = None


class ErrorResponse(BaseModel):
    detail: str


class ModelInfoResponse(BaseModel):
    model_loaded: bool
    model_path: Optional[str] = None
    fallback_mode: bool


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    dependencies: Dict[str, str]

