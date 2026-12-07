"""Tiny JSON store, cross-platform, atomic writes."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import List

from .core import Account

SCHEMA_VERSION = 1


def data_dir() -> Path:
    """TRIALGUARD_HOME wins, then ~/.trialguard on every OS."""
    override = os.environ.get("TRIALGUARD_HOME", "").strip()
    base = Path(override).expanduser() if override else Path.home() / ".trialguard"
    return base


def data_file() -> Path:
    return data_dir() / "accounts.json"


def load() -> List[Account]:
    path = data_file()
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError) as exc:
        raise ValueError("cannot read %s: %s" % (path, exc))
    rows = raw.get("accounts", []) if isinstance(raw, dict) else raw
    accounts = []
    for row in rows:
        try:
            accounts.append(Account.from_dict(row))
        except (ValueError, TypeError):
            continue
    return accounts


def save(accounts: List[Account]) -> Path:
    path = data_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": SCHEMA_VERSION,
        "accounts": [a.to_dict() for a in accounts],
    }
    fd, tmp = tempfile.mkstemp(prefix=".accounts-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(tmp, str(path))
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass
    return path
