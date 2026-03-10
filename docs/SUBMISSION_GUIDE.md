# Internship Submission Guide - LexiScan Auto

## 1) Demo flow (3 minutes)

1. Start server:
   `python -m uvicorn src.api:app --reload --host 0.0.0.0 --port 8000`
2. Open web app:
   `http://127.0.0.1:8000/`
3. Upload one digital contract PDF.
4. Show extracted entities in UI.
5. Upload one scanned PDF (OCR path).
6. Show metadata indicates OCR/native path.
7. Open API docs:
   `http://127.0.0.1:8000/docs`

## 2) Core technical points to explain

- Hybrid extraction approach:
  - direct parse for digital PDFs
  - OCR fallback for scanned PDFs
- Custom legal NER labels:
  - PARTY_NAME, DATE, AMOUNT, TERMINATION_CLAUSE
- Rule-based post-processing for trust and consistency.
- Versioned model storage in `models/version-*`.
- Integration tests and CI for reliability.

## 3) Commands you may be asked to run

- Tests:
  `python -m pytest -q`
- Local API:
  `python -m uvicorn src.api:app --reload`
- Training:
  `python training/train_spacy.py --dataset-path data/contracts_annotated.jsonl --output-dir models`

## 4) Common viva questions

1. Why both OCR and pdfminer?
   Digital PDFs are faster and cleaner via text parse; scanned docs need OCR.
2. Why post-processing after NER?
   NER can be noisy. Validation improves legal reliability and user trust.
3. How to scale?
   Containerize API, run multiple replicas, add async queue for batch processing.
4. How to improve F1?
   Better annotation quality, more legal domain samples, active learning loop.

