# Gacha-Pro · trial-guard

Cross-platform CLI to track free-trial end dates so a subscription never renews
by surprise. Pure Python, no third-party dependencies, no device/emulator
required. Works on **Windows, macOS, and Linux**, and is friendly to automated
agents.

## Why

Free trials usually convert to paid plans automatically. Remembering 3, 6, and
12 month end dates is error-prone. `trialguard` stores the dates locally and
tells you when to cancel before the first charge.

## Install

```bash
git clone https://github.com/Sorosjenaka/Gacha-Pro.git
cd Gacha-Pro
python -m pip install -e .
```

Requires Python 3.9+.

Run without installing:

```bash
python -m trialguard --help
```

## Usage

```bash
# add a trial
trialguard add --email <email> --start 2026-12-07 --months 6 \
  --price 309000 --currency IDR

# list everything
trialguard list

# reminders (exit code 1 when something is due)
trialguard check --warn-days 7,3,1

# mark auto-renew as already canceled
trialguard cancel --email <email>

# remove a record
trialguard remove --id <id>

# backup / restore
trialguard export --out trials.json
trialguard import --file trials.json

# environment check
trialguard doctor
```

Example output:

```
EMAIL                        SERVICE         START      END        DAYS  STATUS
--------------------------------------------------------------------------------
user@example.com             Google AI Pro   2026-12-07 2027-06-07  182  active
```

Statuses: `active`, `ending` (inside the reminder window), `canceled`
(auto-renew off), `expired`.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | success, nothing due |
| 1 | `check` found at least one reminder |
| 2 | invalid input / storage error |

## Automation

`trialguard check` is designed to be run by cron, Task Scheduler, launchd, or a
CI job. `--json` gives machine-readable output; `--today YYYY-MM-DD` makes runs
deterministic for tests.

```bash
# cron: every day at 08:00
0 8 * * * trialguard check --warn-days 7,3,1 || notify-send "Trial ending"
```

Data lives in `~/.trialguard/accounts.json` (override with `TRIALGUARD_HOME`).

## Agent notes

Any agent can drive this repo deterministically:

1. `python -m pip install -e .`
2. `trialguard doctor`
3. `trialguard add ...`
4. `trialguard list --json`
5. `trialguard check --json` (treat exit code 1 as "reminders due", not failure)

No network calls, no credentials, no device access.

## Development

```bash
python -m unittest discover -s tests -v
```

CI runs the suite on Ubuntu, macOS, and Windows (Python 3.9 and 3.12).

## License

MIT. See [LICENSE](LICENSE).
