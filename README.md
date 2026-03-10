<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&height=240&color=0:0f766e,50:1d4ed8,100:0f172a&text=LexiScan%20Auto&fontColor=ffffff&fontAlign=50&fontAlignY=38&desc=Legal%20Contract%20Entity%20Extractor%20(NER)&descAlign=50&descAlignY=60" alt="LexiScan Auto Banner" />
</p>

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white"></a>
  <a href="https://fastapi.tiangolo.com/"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
  <a href="https://spacy.io/"><img alt="spaCy" src="https://img.shields.io/badge/spaCy-NER-09A3D5?style=for-the-badge"></a>
  <a href="https://www.docker.com/"><img alt="Docker" src="https://img.shields.io/badge/Docker-Deployment-2496ED?style=for-the-badge&logo=docker&logoColor=white"></a>
  <img alt="OCR" src="https://img.shields.io/badge/OCR-Tesseract%20%2B%20OpenCV-1F2937?style=for-the-badge">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-16a34a?style=for-the-badge">
</p>

<p align="center">
  <b>LexiScan Auto</b> is a production-style Intelligent Document Processing system that extracts structured legal entities from native and scanned contract PDFs.
</p>

---

## Overview

**Project Title:** Legal Contract Entity Extractor (NER)  
**Brand:** LexiScan Auto

The system extracts:

- `PARTY_NAME`
- `DATE`
- `AMOUNT`
- `TERMINATION_CLAUSE`

It supports:

- Native PDFs (direct text extraction)
- Scanned PDFs (OCR fallback)

---

## Architecture

```text
PDF Upload
  -> PDF Text Detection (pdfminer.six)
      -> Native Text Path
      -> OCR Path (pdf2image + OpenCV + Tesseract)
  -> spaCy NER Inference
  -> Rule-based Post-processing
  -> Structured JSON Response
```

Detailed system notes: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## Core Features

| Module | What it does |
|---|---|
| OCR Pipeline | Handles scanned PDFs via image preprocessing + Tesseract |
| NER Engine | Extracts legal entities with spaCy (plus fallback rules) |
| Validation Layer | Normalizes dates/amounts and filters noisy outputs |
| REST API | FastAPI endpoints for extraction and service observability |
| Web UI | Upload PDF and inspect extracted entities + metadata + JSON |
| Training Pipeline | Doccano-compatible training with F1-based evaluation |
| CI + Tests | Integration and unit test suite with GitHub Actions |

---

## Project Structure

```text
lexiscan-auto/
  .github/workflows/ci.yml
  data/
  docs/
  models/
  scripts/
  src/
    api.py
    cli.py
    config.py
    logging_utils.py
    ner_model.py
    ocr_pipeline.py
    post_processing.py
    schemas.py
    service.py
    system_checks.py
    web/index.html
  tests/
    test_pipeline.py
    test_post_processing.py
  training/
    train_spacy.py
  Dockerfile
  LICENSE
  README.md
  requirements.txt
```

---

## Quick Start

### 1) Install dependencies

```bash
python -m pip install -r requirements.txt
```

Optional transformer model (recommended for training):

```bash
python -m spacy download en_core_web_trf
```

### 2) Run API server

```bash
python -m uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

### 3) Open app

- Web UI: `http://127.0.0.1:8000/`
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Model Info: `http://127.0.0.1:8000/model/info`

---

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/extract` | Extract entities from uploaded PDF |
| `GET` | `/health` | Service + dependency status |
| `GET` | `/model/info` | Loaded model info and fallback mode |
| `GET` | `/` | Web UI |

Example:

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -F "file=@sample_contract.pdf"
```

Expected response shape:

```json
{
  "party_names": [],
  "dates": [],
  "amounts": [],
  "termination_clauses": [],
  "metadata": {}
}
```

---

## Training Pipeline

Train with Doccano-exported JSON/JSONL:

```bash
python training/train_spacy.py \
  --dataset-path data/contracts_annotated.jsonl \
  --output-dir models \
  --base-model en_core_web_trf \
  --epochs 10
```

Model artifacts are saved as versioned folders:

`models/version-YYYYMMDD-HHMMSS/`

---

## Post-processing Rules

- `DATE` -> normalized to `YYYY-MM-DD`
- `AMOUNT` -> accepted only with currency symbol
- `PARTY_NAME` -> cleaned and de-noised
- `TERMINATION_CLAUSE` -> minimum length validation

---

## Tests and Quality

Run tests:

```bash
python -m pytest -q
```

Coverage areas:

- End-to-end extraction API
- Web UI route
- Health/model-info endpoints
- Entity post-processing normalization

CI workflow: `.github/workflows/ci.yml`

---

## Docker

Build:

```bash
docker build -t lexiscan-auto:latest .
```

Run:

```bash
docker run --rm -p 8000:8000 lexiscan-auto:latest
```

---

## Runtime Configuration

| Env Var | Default | Purpose |
|---|---|---|
| `MODEL_ROOT` | `models` | Trained model directory |
| `MODEL_VERSION` | latest | Specific model version |
| `MAX_UPLOAD_SIZE_MB` | `25` | Max upload size |
| `OCR_DPI` | `300` | OCR image DPI |
| `OCR_LANG` | `eng` | Tesseract language |
| `TERMINATION_MIN_LENGTH` | `25` | Clause validation threshold |
| `LOG_LEVEL` | `INFO` | Log verbosity |
| `LOG_JSON` | `false` | JSON log format toggle |
| `TESSERACT_CMD` | unset | Custom Tesseract binary path |

---

## 4-Week Development Plan

| Week | Work Completed |
|---|---|
| Week 1 | Project setup, dependency baseline, OCR + native PDF text detection |
| Week 2 | NER module, Doccano training ingestion, F1 evaluation pipeline |
| Week 3 | Post-processing validation rules, service orchestration, testing |
| Week 4 | FastAPI production endpoints, Web UI, Docker, CI, submission docs |

---

## Submission Docs

- [docs/SUBMISSION_GUIDE.md](docs/SUBMISSION_GUIDE.md)
- [docs/COMMIT_PLAN.md](docs/COMMIT_PLAN.md)
- [docs/GIT_BOOTSTRAP.md](docs/GIT_BOOTSTRAP.md)

---

## License

MIT License. See [LICENSE](LICENSE).

