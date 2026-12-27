# Easebox API

The server side of Easebox. It is a small FastAPI application that also serves
the built web app, so the whole product runs as one process.

## Run it locally

You need Python 3.12 or newer and `ffmpeg` on your PATH.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
APP_ENVIRONMENT=development uvicorn app.main:create_app --factory --reload
```

The API listens on http://127.0.0.1:8000. In development the interactive
reference is at http://127.0.0.1:8000/api/docs.

## Checks

```bash
ruff format --check . && ruff check .   # style and lint
mypy                                    # static types (strict)
pytest                                  # unit and integration tests
```

The integration tests run the real download pipeline against a clip served
from localhost, so they need `ffmpeg` but no internet access.

## Layout

```
app/
  main.py            application factory
  config.py          settings (environment variables that start with APP_)
  core/              shared pieces: errors, link validation, rate limiting,
                     security headers, static site
  tools/             one package per tool, each exposing a router
tests/
```

See `docs/ARCHITECTURE.md` and `docs/ADDING_A_TOOL.md` in the repository root.
