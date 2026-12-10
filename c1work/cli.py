"""Command line front end.

Exit codes are part of the contract, because a CI job or a shell script gates on
them: 0 success, 1 a digest mismatch (``--expect``), 2 bad input. argparse keeps
its own 2 for a malformed command line, so the whole surface uses 2 for "the
caller asked for something impossible".
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from .core import InvalidArgument, TaskResult, run_task, verify

EXIT_OK = 0
EXIT_MISMATCH = 1
EXIT_INPUT = 2


def _render(res: TaskResult, as_json: bool) -> str:
    if as_json:
        return json.dumps(res.as_dict(), sort_keys=True)
    return f"{res.task_id} ({res.account}): {res.status} [{res.digest_sha256[:12]}]"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="c1work",
        description="Attest a c1work task/account pair with a deterministic digest.",
    )
    # ``--account`` repeats, so a script can attest a batch in one process.
    p.add_argument(
        "--account",
        action="append",
        metavar="LABEL",
        help="account label; repeat with --many for a batch (default: p account)",
    )
    p.add_argument("--task", default="c1work", help="task id (default: c1work)")
    p.add_argument("--json", action="store_true", help="print each result as JSON")
    p.add_argument(
        "--expect",
        metavar="HEX",
        help="compare against a known digest; exit 1 when it differs",
    )
    p.add_argument(
        "--many",
        action="store_true",
        help="treat every --account as a separate pair and print one line each",
    )
    return p


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    accounts = args.account or ["p account"]
    if not args.many:
        accounts = accounts[-1:]  # without --many the last value wins, as usual

    try:
        results = [run_task(account=a, task_id=args.task) for a in accounts]
    except InvalidArgument as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INPUT

    for res in results:
        print(_render(res, args.json))

    if args.expect:
        if all(verify(res.task_id, res.account, args.expect) for res in results):
            print("ok: digest matches --expect", file=sys.stderr)
        else:
            print("mismatch: digest does not match --expect", file=sys.stderr)
            return EXIT_MISMATCH
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
