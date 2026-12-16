# Backend

## Run locally

From the repository root in PowerShell:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m uvicorn app.main:app --reload --port 8000
```

The health endpoint is available at `http://localhost:8000/api/health`.

## Lint and format

Ruff is installed in the backend virtual environment by `requirements-dev.txt`. From
this directory, run these PowerShell commands:

```powershell
python -m ruff check app
python -m ruff check app --fix
python -m ruff format app
python -m ruff format --check app
```

The shared Ruff configuration is in `pyproject.toml`. It sets an 88-character line
length, enables common Python correctness checks and import sorting, and uses Ruff's
formatter. VS Code uses the same virtual environment and applies Ruff formatting and
safe fixes when a Python file is saved.
