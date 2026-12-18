#!/usr/bin/env -S uv run --script --locked
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2"]
# ///
"""The single gate for this repository.

Stages, in order:

  1. policy        provenance, kind allowlists, reserved-material scan, counts,
                   dependencies, pinned schema/ruleset, and license allowlist
  2. export        regenerate with --fix, otherwise verify the committed JSON is current

Neither stage loads the export in the engine; that check is run outside this repository.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pack_export


def _print_problems(title: str, problems: list[str]) -> None:
    print(f"preflight: {title}", file=sys.stderr)

    for problem in problems:
        print(f"  {problem}", file=sys.stderr)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=pack_export.repository_root(),
        help="repository root; defaults to the parent of eng/",
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="regenerate export/ before verifying it",
    )
    args = parser.parse_args(argv)
    root = args.root.expanduser().resolve()

    policy_problems = pack_export.check_policy(root)

    if policy_problems:
        _print_problems("policy checks failed", policy_problems)
        return 1

    print("preflight: policy checks passed")

    try:
        if args.fix:
            written = pack_export.write_export(root)

            for path in written:
                print(f"preflight: wrote {path}")
        else:
            export_problems = pack_export.check_export(root)

            if export_problems:
                _print_problems("export is stale", export_problems)
                return 1

            print("preflight: export is current")
    except pack_export.PackError as error:
        print(f"preflight: {error}", file=sys.stderr)
        return 1

    print("preflight passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
