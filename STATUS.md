# STATUS

## What was built

`sourdough-starter-log` is a local-first Python CLI for home sourdough bakers.
It stores starter feedings and bake outcomes in one JSON file, computes timing
suggestions from the user's own history, exports Markdown and CSV, and offers
an optional summary through a configurable OpenAI-compatible endpoint that
defaults to a local Ollama server.

Package layout:

- `sourdough_log/store.py` - atomic JSON storage, validation, record creation
- `sourdough_log/analysis.py` - timing suggestions and change summaries
- `sourdough_log/export.py` - Markdown and CSV exporters
- `sourdough_log/llm.py` - optional OpenAI-compatible client (stdlib only)
- `sourdough_log/cli.py` - argparse command surface
- `sourdough_log/__main__.py` - `python3 -m sourdough_log` entry point
- `tests/` - 37 offline pytest tests across storage, analysis, export, LLM, CLI

## How to run

```bash
python3 -m pip install -e .
sourdough-log feed --ratio 1:5:5 --hydration 100 --temp 68 --rise-hours 9
sourdough-log bake --hydration 78 --bulk-hours 5.5 --temp 74 --score 9
sourdough-log list
sourdough-log suggest
sourdough-log export --format markdown --out log.md
sourdough-log export --format csv --out exports/
```

Optional local summary (offline except to Ollama):

```bash
ollama pull llama3.2
sourdough-log summarize
```

Override the endpoint with `--base-url`, `--model`, or the
`SOURDOUGH_LLM_BASE_URL` / `SOURDOUGH_LLM_MODEL` environment variables. An
optional key is read from `SOURDOUGH_LLM_API_KEY`; nothing is stored to disk.

## Verification results

- `python3 -m pytest -q` -> 37 passed in under 0.1s, no network access.
- End-to-end smoke test exercised `feed`, two `bake` calls, `list`, `suggest`,
  Markdown export, and CSV export against a temporary data file.
- `summarize` failure path verified against a closed local port: exits 1 with a
  clear message and no traceback.
- All commands work without Ollama; only `summarize` needs an endpoint.
- Data writes are atomic (temp file + `os.replace`).
- No API keys, secrets, personal data, or `.github/workflows` files are present.

## Known gaps

- Suggestions are simple deterministic comparisons (bulk time, temperature,
  score bands), not statistical modeling; with only two bakes the advice is
  intentionally conservative.
- Temperature is stored in Fahrenheit only.
- CSV export writes two files (`feedings.csv`, `bakes.csv`); there is no single
  combined CSV.
- The optional LLM summary is not exercised against a live model in tests; the
  request/response handling is covered with a fake HTTP response.
- No packaging or publishing was performed, per project instructions.
