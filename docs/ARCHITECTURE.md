# Architecture Deep Dive - LexiScan Auto

## Service boundaries

## 1) API layer

- File: `src/api.py`
- Responsibilities:
  - request validation
  - response schema enforcement
  - endpoint orchestration
  - HTTP error mapping

## 2) Extraction service

- File: `src/service.py`
- Responsibilities:
  - call OCR pipeline
  - call NER model
  - call post-processing rules
  - return final payload with operational metadata

## 3) OCR subsystem

- File: `src/ocr_pipeline.py`
- Strategy:
  - detect extractable text with `pdfminer.six`
  - fallback to OCR when text quality is insufficient
  - preprocess pages with OpenCV before Tesseract

## 4) NER subsystem

- File: `src/ner_model.py`
- Strategy:
  - load latest versioned spaCy model from `models/`
  - if no model exists, fallback to rules to keep service available
  - regex backfill for baseline resilience

## 5) Post-processing subsystem

- File: `src/post_processing.py`
- Rules:
  - date normalization (`YYYY-MM-DD`)
  - amount validation with currency symbol
  - party name cleanup
  - termination clause minimum length guard

## 6) Runtime platform

- Config: `src/config.py`
- Logging: `src/logging_utils.py`
- Health checks: `src/system_checks.py`
- API contracts: `src/schemas.py`

## Non-functional qualities

- Reliability:
  - integration + unit tests
  - CI pipeline in `.github/workflows/ci.yml`
- Operability:
  - health and model info endpoints
  - structured logs for extraction stages
- Deployability:
  - Dockerized runtime with OCR dependencies
  - scripts for local run and endpoint invocation

