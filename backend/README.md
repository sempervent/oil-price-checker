# Backend (`oil-price-tracker`)

FastAPI application package is `app/`.

## Common commands

```bash
pip install -e ".[dev]"
alembic upgrade head
opt-cli bootstrap
uvicorn app.main:app --reload --port 8000
celery -A app.celery_app.celery_app worker --loglevel=INFO
celery -A app.celery_app.celery_app beat --loglevel=INFO
pytest
ruff check app tests
mypy app
```

CLI entry point: `opt-cli` (see `pyproject.toml`).
