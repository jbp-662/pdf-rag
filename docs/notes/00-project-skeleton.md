# 00 · Project skeleton

What this step adds, and why each piece is there. No RAG logic yet: this is the ground everything else stands on.

## Files

| File | What it does | Why it matters |
|---|---|---|
| `pyproject.toml` | Project metadata, dependencies, and settings for ruff and pytest | One standard file instead of `setup.py` + `requirements.txt` + several tool configs |
| `uv.lock` | Exact version of every package, direct and indirect | Anyone (and CI) installs exactly the same versions: "works on my machine" goes away |
| `.python-version` | Pins Python 3.12 | uv downloads and uses it automatically |
| `src/pdf_rag/` | The application package | **src layout:** tests import the *installed* package, not files that happen to be in the folder, so packaging mistakes show up early |
| `src/pdf_rag/config.py` | Typed settings from environment variables / `.env` | **12-factor config:** the same code runs locally, in CI and in prod with different env vars. A wrong value fails at startup, not halfway through ingesting 172 pages |
| `src/pdf_rag/logging.py` | Text logs for humans, JSON logs for machines | JSON lines can be searched and filtered (`doc_id = c3-2024`) in any log tool. Tracing comes in Phase 8 |
| `tests/` | pytest tests | Every step adds tests; CI runs them on every push |
| `docker-compose.yml` | Runs Qdrant locally, version pinned, data kept in a volume | One command (`make qdrant-up`) gives every developer the same database |
| `.env.example` | Lists every setting with a safe default | Documents config; the real `.env` is gitignored so secrets never reach git |
| `Makefile` | Short names for common commands | `make check` = exactly what CI runs |
| `scripts/check_licenses.sh` | Fails if a runtime dependency is not permissively licensed | Keeps the MIT repo legally clean; see `docs/THIRD_PARTY_LICENSES.md` |
| `.github/workflows/ci.yml` | Runs lint, tests and the license check on every push and PR | Problems are caught before merge, not after |

## Decisions in this step

- **uv over pip/poetry:** one fast tool for Python versions, virtual environments, locking and running commands.
  Poetry would also work; uv is faster and simpler for a new project.
- **pydantic-settings over reading `os.environ` by hand:** types, defaults and validation in one class.
- **Standard-library logging over a logging library:** no extra dependency, and enough for now.
- **License check is an allow list, not a block list:** a block list only catches licenses you thought of.
  An allow list also fails on an UNKNOWN or unusual license, so a person has to look. (Found while building this:
  pip-licenses only matches names exactly unless `--partial-match` is set, so `GPL` did not catch `GPL-3.0-or-later`.
  The check was tested against a real GPL package to prove it fails.)
- **Dev tools are not license-checked:** pytest and ruff are not shipped with the code, only used to build it.

## Try it

```bash
make install       # create .venv from uv.lock
make check         # lint + tests + license check
make qdrant-up     # start Qdrant, dashboard at http://localhost:6333/dashboard
make qdrant-down
```

## Can I explain?

1. What is the difference between `pyproject.toml` and `uv.lock`? Why commit both?
2. What problem does the `src/` layout prevent?
3. If someone sets `PDF_RAG_LOG_LEVEL=LOUD`, what happens and when? Why is that better than a default?
4. Why does `configure_logging()` replace the handlers instead of adding one?
5. Why pin `qdrant/qdrant:v1.21.0` instead of `latest`? What does the volume do?
6. Why is an AGPL dependency a problem in an MIT repo, and why is an allow list safer than a block list?
7. What exactly runs in CI, and what does `uv sync --locked` protect against?
