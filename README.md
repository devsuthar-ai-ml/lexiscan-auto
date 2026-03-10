# LexiScan Auto

Production-grade Intelligent Document Processing pipeline for legal contracts.

Project Title: Legal Contract Entity Extractor (NER)  
Brand: LexiScan Auto

## 1) What this project does

LexiScan Auto accepts a contract PDF and returns structured JSON with:

- `PARTY_NAME`
- `DATE`
- `AMOUNT`
- `TERMINATION_CLAUSE`

It supports:

- Native/digital PDFs (text already present)
- Scanned PDFs (OCR required)

## 2) Real-world use case

Large legal/financial firms handle millions of contracts. Manual review is slow and inconsistent.  
This system automates extraction and indexing so legal teams can search key entities quickly.

## 3) End-to-end architecture

```text
PDF Upload
  -> PDF text detection (pdfminer.six)
      -> If text exists: direct text extraction
      -> Else: OCR pipeline (pdf2image + OpenCV + Tesseract)
  -> spaCy NER inference
  -> Rule-based post-processing validation
  -> Structured JSON response
```

Detailed architecture notes:

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## 4) Project structure

```text
lexiscan-auto/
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
    web/
      index.html
  training/
    train_spacy.py
  tests/
    test_post_processing.py
    test_pipeline.py
  .github/workflows/ci.yml
  Dockerfile
  requirements.txt
  .gitignore
  README.md
```

## 5) Local setup

From project root:

```bash
python -m pip install -r requirements.txt
```

Optional but recommended for transformer training:

```bash
python -m spacy download en_core_web_trf
```

System dependencies for OCR:

- Tesseract OCR installed and accessible
- Poppler installed for `pdf2image`

## 6) Run the application

```bash
python -m uvicorn src.api:app --reload --host 0.0.0.0 --port 8000
```

Open:

- Web UI: `http://127.0.0.1:8000/`
- Swagger Docs: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/health`
- Model Info: `http://127.0.0.1:8000/model/info`

CLI mode (without web server):

```bash
python -m src.cli --input-pdf data/sample_contract.pdf --output-json data/output.json
```

PowerShell helper scripts:

- `scripts/run_local.ps1`
- `scripts/invoke_extract.ps1 -PdfPath <path>`
- `scripts/run_tests.ps1`

## 7) Web UI workflow (for internship demo)

1. Open `http://127.0.0.1:8000/`
2. Upload legal contract PDF
3. Click `Extract Entities`
4. Observe extracted data in cards and raw JSON panel

Output shape:

```json
{
  "party_names": [],
  "dates": [],
  "amounts": [],
  "termination_clauses": [],
  "metadata": {}
}
```

## 8) API usage

### Endpoint

- `POST /extract` (multipart/form-data, PDF file)
- `GET /health`
- `GET /model/info`

### Example cURL

```bash
curl -X POST "http://127.0.0.1:8000/extract" \
  -F "file=@sample_contract.pdf"
```

## 9) NER training pipeline

Training script:

```bash
python training/train_spacy.py \
  --dataset-path data/contracts_annotated.jsonl \
  --output-dir models \
  --base-model en_core_web_trf \
  --epochs 10
```

Trained models are saved under:

`models/version-YYYYMMDD-HHMMSS/`

Includes:

- model artifacts
- `metrics.json` with entity precision/recall/F1

## 10) Doccano annotation guide

Create labels in Doccano:

- `PARTY_NAME`
- `DATE`
- `AMOUNT`
- `TERMINATION_CLAUSE`

Export JSONL and train directly.

Example record:

```json
{
  "text": "This agreement is made between ABC Corp and XYZ Ltd on Jan 10, 2024 for $50,000.",
  "entities": [
    [31, 39, "PARTY_NAME"],
    [44, 52, "PARTY_NAME"],
    [56, 67, "DATE"],
    [72, 79, "AMOUNT"]
  ]
}
```

## 11) Post-processing rules

- `DATE`: normalized to `YYYY-MM-DD`
- `AMOUNT`: accepted only if currency symbol exists
- `PARTY_NAME`: noise token cleanup
- `TERMINATION_CLAUSE`: minimum text length validation

## 12) Tests

Run tests:

```bash
python -m pytest -q
```

Current integration tests cover:

- `/extract` returns expected JSON keys
- `/` serves web UI HTML
- `/health` and `/model/info` service observability checks
- post-processing unit validation

## 13) Docker

Build:

```bash
docker build -t lexiscan-auto:latest .
```

Run:

```bash
docker run --rm -p 8000:8000 lexiscan-auto:latest
```

## 14) Logging

Structured logs are captured for:

- PDF uploads
- OCR path selection and page-level OCR
- NER inference
- post-processing summaries
- failures/exceptions

Enable JSON logs:

```bash
set LOG_JSON=true
```

## 15) Runtime configuration (env vars)

- `MODEL_ROOT` (default: `models`)
- `MODEL_VERSION` (default: latest available)
- `MAX_UPLOAD_SIZE_MB` (default: `25`)
- `OCR_DPI` (default: `300`)
- `OCR_LANG` (default: `eng`)
- `TERMINATION_MIN_LENGTH` (default: `25`)
- `LOG_LEVEL` (default: `INFO`)
- `LOG_JSON` (default: `false`)
- `TESSERACT_CMD` (optional absolute path)

## 16) Suggested commit plan (weekly)

Week 1:

- project scaffold
- OCR pipeline
- PDF text detection

Week 2:

- NER module
- training pipeline
- Doccano integration

Week 3:

- post-processing and validation
- evaluation and robustness

Week 4:

- FastAPI deployment
- web UI for demo
- Docker and tests

Granular commit plan for high commit count:

- [`docs/COMMIT_PLAN.md`](docs/COMMIT_PLAN.md)
- [`docs/GIT_BOOTSTRAP.md`](docs/GIT_BOOTSTRAP.md)

Submission demo script:

- [`docs/SUBMISSION_GUIDE.md`](docs/SUBMISSION_GUIDE.md)

## 17) Internship submission checklist

- [x] End-to-end working pipeline
- [x] OCR for scanned PDFs
- [x] NER extraction service
- [x] Rule-based validation
- [x] FastAPI REST endpoint
- [x] Web UI for non-technical demo
- [x] Test coverage (integration)
- [x] Dockerized deployment
- [x] Documentation

## 18) License

MIT. See `LICENSE`.
