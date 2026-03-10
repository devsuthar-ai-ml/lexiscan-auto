# LexiScan Auto - High-Quality Commit Plan

Use this sequence to create a strong internship-friendly commit history (35+ commits).

## Phase 1: Foundation

1. `chore: initialize project structure for lexiscan-auto`
2. `chore: add python dependencies and gitignore`
3. `feat: add ocr pipeline with native pdf text detection`
4. `feat: add scanned pdf ocr fallback using pytesseract`
5. `test: add integration test scaffold for extraction api`

## Phase 2: Modeling

6. `feat: add legal ner wrapper with model version discovery`
7. `feat: add regex-based fallback extraction for cold start`
8. `feat: add post-processing rules for date and amount normalization`
9. `feat: add termination clause and party cleanup validation`
10. `refactor: deduplicate entity extraction utilities`

## Phase 3: API and Productization

11. `feat: add fastapi extract endpoint with file validation`
12. `feat: add structured logging for upload and inference events`
13. `feat: add health endpoint for service heartbeat`
14. `feat: add model info endpoint for observability`
15. `feat: add extraction service orchestration layer`
16. `refactor: split runtime settings into config module`
17. `refactor: add pydantic response schemas for strong contracts`

## Phase 4: UI and UX

18. `feat: add web ui route for non-technical users`
19. `feat: build responsive drag-drop pdf upload interface`
20. `feat: add live extraction status and error rendering`
21. `feat: add metadata panel and raw json viewer`
22. `style: improve ui theme and typography for demo quality`

## Phase 5: Training and Data

23. `feat: add doccano json/jsonl dataset ingestion`
24. `feat: implement spacy training loop with transfer learning`
25. `feat: add evaluation metrics persistence with f1 precision recall`
26. `feat: add model versioned save path strategy`
27. `docs: add annotation workflow and dataset example`

## Phase 6: Reliability

28. `test: add post-processing unit tests`
29. `test: add health and model info endpoint tests`
30. `test: add ui route smoke test`
31. `chore: add ci workflow for automated pytest runs`
32. `chore: add local run and api invocation scripts`

## Phase 7: Deployment and Documentation

33. `feat: add dockerfile with ocr system dependencies`
34. `docs: add architecture and production setup guide`
35. `docs: add internship submission checklist and demo flow`
36. `docs: add commit strategy and branch workflow guide`

## Recommended Branching

- `main`: stable and demo-ready
- `dev`: integration branch
- feature branches:
  - `feature/ocr-pipeline`
  - `feature/ner-model`
  - `feature/api-service`
  - `feature/web-ui`
  - `feature/training-pipeline`
  - `chore/ci-docs`

## Suggested PR Discipline

- Keep PR size under 500 lines where practical.
- Include:
  - scope summary
  - before/after behavior
  - test evidence
  - screenshots for UI PRs

