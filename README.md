# Sourdough Starter Log

A local-first command-line tool for home sourdough bakers. Log feedings (ratio,
hydration, room temperature, rise time) and bake results (bulk time, oven
spring, crumb, sourness, score), then get timing suggestions based on your own
past bakes. Export everything to Markdown or CSV. No accounts, no sign-in, no
cloud.

Built and maintained by [Asdale Dynamics, LLC](https://dylanasdale.github.io).

## Why

Sourdough notes usually live in three places: a note on the counter, a photo on
your phone, and a message to yourself. When a loaf comes out dense, you cannot
tell whether the room was cold, the bulk was short, or the starter was slow.
This tool keeps those facts in one JSON file and compares your bakes so the
next change is a deliberate one.

## Requirements

- Python 3.9 or newer
- No third-party runtime dependencies

## Install

From the project folder:

```bash
python3 -m pip install -e .
```

If your system Python is externally managed (common on Debian/Ubuntu), use a
virtual environment:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
```

That installs the `sourdough-log` command. You can also run the package without
installing it:

```bash
PYTHONPATH=. python3 -m sourdough_log --help
```

## Usage

Log a starter feeding:

```bash
sourdough-log feed --ratio 1:5:5 --hydration 100 --temp 68 --rise-hours 9 --notes "doubled by morning"
```

Log a bake result:

```bash
sourdough-log bake --hydration 78 --bulk-hours 5.5 --temp 74 --oven-spring 4 --crumb 4 --sourness 2 --score 9 --notes "open crumb, good spring"
```

See everything you have logged:

```bash
sourdough-log list
```

Get timing suggestions from your history:

```bash
sourdough-log suggest
```

Export to Markdown:

```bash
sourdough-log export --format markdown --out sourdough-log.md
```

Export to CSV (writes `feedings.csv` and `bakes.csv` into the directory):

```bash
sourdough-log export --format csv --out exports/
```

Use a specific data file instead of the default:

```bash
sourdough-log --data ./my-log.json suggest
sourdough-log suggest --data ./my-log.json
```

Both positions work. The default log lives at
`$SOURDOUGH_LOG_DATA`, or `$XDG_DATA_HOME/sourdough-log/log.json`, or
`~/.local/share/sourdough-log/log.json`.

## Optional AI summary

The `summarize` command sends only your logged numbers and notes to an
OpenAI-compatible chat endpoint. It defaults to a local Ollama server, so no
data leaves your machine by default.

```bash
ollama pull llama3.2
sourdough-log summarize
```

Point it at a different endpoint or model with flags or environment variables:

```bash
sourdough-log summarize --base-url http://localhost:11434/v1 --model llama3.2
export SOURDOUGH_LLM_BASE_URL=http://localhost:11434/v1
export SOURDOUGH_LLM_MODEL=llama3.2
sourdough-log summarize
```

If a remote host requires a key, read it from the environment rather than
committing it:

```bash
export SOURDOUGH_LLM_API_KEY=your-key-here
```

`summarize` is optional. Every other command works fully offline.

## Commands at a glance

| Command | What it does |
| --- | --- |
| `feed` | Add a starter feeding record |
| `bake` | Add a bake result record |
| `list` | Print logged feedings and bakes |
| `suggest` | Compare bakes and print timing advice |
| `export` | Write Markdown or CSV files |
| `summarize` | Optional LLM summary of recent changes |

Run `sourdough-log <command> --help` for every option.

## Testing

The test suite runs offline and uses only the standard library plus pytest:

```bash
python3 -m pip install pytest
python3 -m pytest
```

Expected result: all tests pass with no network access.

## Data and privacy

- Records are stored in one local JSON file.
- No accounts, telemetry, or background sync.
- `summarize` is opt-in and defaults to a local endpoint.
- No API keys are written to disk by this project.

## License

MIT. See [LICENSE](LICENSE).

Copyright (c) 2026 Asdale Dynamics, LLC.
