# Git Bootstrap and Commit Execution

If your folder is not a Git repo yet:

```bash
git init
git branch -M main
git add .
git commit -m "chore: initialize lexiscan-auto base project"
```

## Recommended high-quality commit execution

Use the commit sequence from `docs/COMMIT_PLAN.md` and commit by scope.

Example:

```bash
git add src/ocr_pipeline.py
git commit -m "feat: add ocr pipeline with native pdf text detection"

git add src/ner_model.py src/post_processing.py
git commit -m "feat: implement legal entity extraction and validation rules"

git add src/api.py src/service.py src/schemas.py src/config.py src/logging_utils.py src/system_checks.py
git commit -m "feat: add production api orchestration and observability endpoints"

git add src/web/index.html
git commit -m "feat: add responsive upload ui for contract extraction"

git add tests/
git commit -m "test: add integration and unit tests for pipeline and validation"

git add docs/ README.md
git commit -m "docs: add architecture, submission guide, and commit roadmap"
```

## Branch + PR strategy (recommended)

```bash
git checkout -b feature/ocr-ner-core
# commits...
git checkout main
git merge --no-ff feature/ocr-ner-core
```

Repeat for:

- `feature/api-observability`
- `feature/web-ui`
- `feature/testing-ci`
- `docs/submission-kit`

