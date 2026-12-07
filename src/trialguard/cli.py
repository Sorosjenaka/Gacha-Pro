"""Command line interface."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from typing import List, Optional

from . import __version__
from .core import (
    DEFAULT_WARN_DAYS,
    Account,
    parse_date,
    parse_warn_days,
    sort_accounts,
)
from . import store

EXIT_OK = 0
EXIT_REMINDER = 1
EXIT_ERROR = 2

HEADER = "%-28s %-15s %-10s %-10s %5s  %s" % (
    "EMAIL", "SERVICE", "START", "END", "DAYS", "STATUS")
RULE = "-" * len(HEADER)


def _utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _row(a: Account, today: date) -> str:
    return "%-28s %-15s %-10s %-10s %5d  %s" % (
        a.email[:28], a.service[:15], a.start_date.isoformat(),
        a.end_date.isoformat(), a.days_left(today), a.status(today))


def _print_accounts(accounts: List[Account], today: date) -> None:
    print(HEADER)
    print(RULE)
    for a in accounts:
        print(_row(a, today))


def _resolve_today(value: Optional[str]) -> date:
    return parse_date(value) if value else date.today()


def cmd_add(args, today: date) -> int:
    account = Account(
        email=args.email,
        start=args.start,
        months=args.months,
        service=args.service,
        price=args.price,
        currency=args.currency,
        canceled=args.canceled,
        notes=args.notes or "",
    )
    accounts = store.load()
    if any(a.email.lower() == account.email.lower()
           and a.service.lower() == account.service.lower()
           and a.start == account.start for a in accounts):
        print("[!] already tracked: %s (%s, start %s)"
              % (account.email, account.service, account.start))
        return EXIT_OK
    accounts.append(account)
    path = store.save(accounts)
    print("[+] added %s" % account.describe(today))
    print("    id=%s  file=%s" % (account.id, path))
    return EXIT_OK


def cmd_list(args, today: date) -> int:
    accounts = sort_accounts(store.load())
    if not accounts:
        print("No trials tracked yet. Add one with: trialguard add --email <email> --start YYYY-MM-DD --months 6")
        return EXIT_OK
    if args.json:
        print(json.dumps([a.to_dict() for a in accounts], indent=2))
        return EXIT_OK
    _print_accounts(accounts, today)
    return EXIT_OK


def cmd_check(args, today: date) -> int:
    warn_days = parse_warn_days(args.warn_days)
    accounts = store.load()
    due = [a for a in accounts if a.is_due(today, warn_days)]
    if args.json:
        print(json.dumps([a.to_dict() for a in due], indent=2))
    else:
        if not due:
            print("Nothing due today (window: %s days)." % ",".join(map(str, warn_days)))
        for a in sort_accounts(due):
            print("[REMIND] %s -> cancel auto-renew before %s"
                  % (a.describe(today), a.end_date.isoformat()))
    return EXIT_REMINDER if due else EXIT_OK


def cmd_remove(args, today: date) -> int:
    accounts = store.load()
    keep = []
    removed = []
    for a in accounts:
        match = (args.id and a.id == args.id) or (
            args.email and a.email.lower() == args.email.lower())
        (removed if match else keep).append(a)
    if not removed:
        print("[!] not found")
        return EXIT_ERROR
    store.save(keep)
    for a in removed:
        print("[-] removed %s (%s)" % (a.email, a.id))
    return EXIT_OK


def cmd_cancel(args, today: date) -> int:
    accounts = store.load()
    hit = 0
    for a in accounts:
        if (args.id and a.id == args.id) or (args.email and a.email.lower() == args.email.lower()):
            a.canceled = True
            hit += 1
    if not hit:
        print("[!] not found")
        return EXIT_ERROR
    store.save(accounts)
    print("[+] auto-renew marked OFF for %d record(s). Benefits usually stay until end date." % hit)
    return EXIT_OK


def cmd_doctor(args, today: date) -> int:
    print("trialguard %s" % __version__)
    print("python      : %s" % sys.version.split()[0])
    print("platform    : %s" % sys.platform)
    print("data file   : %s" % store.data_file())
    print("today       : %s" % today.isoformat())
    try:
        accounts = store.load()
        store.save(accounts)
        print("store       : writable (%d record(s))" % len(accounts))
    except Exception as exc:  # noqa: BLE001
        print("store       : ERROR %s" % exc)
        return EXIT_ERROR
    return EXIT_OK


def cmd_export(args, today: date) -> int:
    accounts = store.load()
    text = json.dumps({"version": 1, "accounts": [a.to_dict() for a in accounts]},
                      ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print("[+] exported %d record(s) to %s" % (len(accounts), args.out))
    else:
        print(text)
    return EXIT_OK


def cmd_import(args, today: date) -> int:
    raw = Path(args.file).read_text(encoding="utf-8")
    payload = json.loads(raw)
    rows = payload.get("accounts", []) if isinstance(payload, dict) else payload
    accounts = store.load()
    seen = {(a.email.lower(), a.service.lower(), a.start) for a in accounts}
    added = 0
    for row in rows:
        try:
            account = Account.from_dict(row)
        except (ValueError, TypeError):
            continue
        key = (account.email.lower(), account.service.lower(), account.start)
        if key in seen:
            continue
        seen.add(key)
        accounts.append(account)
        added += 1
    store.save(accounts)
    print("[+] imported %d record(s)" % added)
    return EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="trialguard",
        description="Track free-trial end dates and avoid surprise charges.")
    ap.add_argument("--version", action="version", version="trialguard " + __version__)
    ap.add_argument("--today", default=None, help="override today (YYYY-MM-DD)")
    sub = ap.add_subparsers(dest="command", required=True)

    p = sub.add_parser("add", help="add a trial")
    p.add_argument("--email", required=True)
    p.add_argument("--start", required=True, help="trial start date (YYYY-MM-DD)")
    p.add_argument("--months", required=True, type=int, help="trial length in months")
    p.add_argument("--service", default="Google AI Pro")
    p.add_argument("--price", default=0.0, type=float, help="price after trial")
    p.add_argument("--currency", default="IDR")
    p.add_argument("--canceled", action="store_true", help="auto-renew already off")
    p.add_argument("--notes", default="")
    p.set_defaults(func=cmd_add)

    p = sub.add_parser("list", help="list tracked trials")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_list)

    p = sub.add_parser("check", help="print reminders; exit 1 when something is due")
    p.add_argument("--warn-days", default="7,3,1")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("remove", help="remove a record")
    p.add_argument("--id", default="")
    p.add_argument("--email", default="")
    p.set_defaults(func=cmd_remove)

    p = sub.add_parser("cancel", help="mark auto-renew as OFF")
    p.add_argument("--id", default="")
    p.add_argument("--email", default="")
    p.set_defaults(func=cmd_cancel)

    p = sub.add_parser("export", help="export JSON")
    p.add_argument("--out", default="")
    p.set_defaults(func=cmd_export)

    p = sub.add_parser("import", help="import JSON")
    p.add_argument("--file", required=True)
    p.set_defaults(func=cmd_import)

    p = sub.add_parser("doctor", help="environment self-check")
    p.set_defaults(func=cmd_doctor)
    return ap


def main(argv: Optional[List[str]] = None) -> int:
    _utf8()
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        today = _resolve_today(args.today)
    except ValueError:
        print("[X] invalid --today, use YYYY-MM-DD")
        return EXIT_ERROR
    try:
        return int(args.func(args, today))
    except ValueError as exc:
        print("[X] %s" % exc)
        return EXIT_ERROR
    except FileNotFoundError as exc:
        print("[X] file not found: %s" % exc)
        return EXIT_ERROR
    except json.JSONDecodeError as exc:
        print("[X] invalid JSON: %s" % exc)
        return EXIT_ERROR


if __name__ == "__main__":
    sys.exit(main())
