#!/usr/bin/env -S uv run --script --locked
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2"]
# ///
"""Regenerate the engine JSON export from the authored YAML packs.

Run with ``--check`` to verify the committed export without writing it. The
preflight gate uses the same functions.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pack_export


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        default=None,
        help="repository root; defaults to the parent of eng/",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="verify the committed export instead of writing it",
    )
    args = parser.parse_args(argv)
    root = (
        pack_export.repository_root()
        if args.root is None
        else Path(args.root).expanduser().resolve()
    )

    try:
        if args.check:
            problems = pack_export.check_export(root)

            if problems:
                for problem in problems:
                    print(problem, file=sys.stderr)
                return 1

            print("export is up to date.")
            return 0

        written = pack_export.write_export(root)

        for path in written:
            print(f"wrote {path}")

        return 0
    except pack_export.PackError as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
