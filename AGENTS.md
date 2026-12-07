# Agent guide

This repository is a small, dependency-free Python CLI. Anything below is safe
to run non-interactively.

## Setup

```bash
python -m pip install -e .
```

Python 3.9+ is required. No network access, credentials, or devices are used.

## Verify

```bash
trialguard doctor
python -m unittest discover -s tests -v
```

## Typical task

```bash
trialguard add --email <email> --start YYYY-MM-DD --months 6 --price 309000 --currency IDR
trialguard list --json
trialguard check --json --warn-days 7,3,1
```

`check` exits `0` when nothing is due, `1` when at least one reminder fires, and
`2` on invalid input. Exit code `1` is a normal result, not a crash.

## Conventions

- Keep the package importable with the standard library only.
- Dates are ISO `YYYY-MM-DD`; all math is calendar-month based.
- New behaviour needs a unittest in `tests/`.
- Output must stay ASCII-safe so Windows consoles do not break.
- Do not add telemetry or network calls.

## Layout

```
src/trialguard/core.py    date math + status
src/trialguard/store.py   JSON store (atomic write)
src/trialguard/cli.py     argparse CLI
tests/                    unittest suite
```
