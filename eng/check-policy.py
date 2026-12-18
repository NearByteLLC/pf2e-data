#!/usr/bin/env -S uv run --script --locked
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2"]
# ///
"""Check provenance, definition kinds, reserved terms, dependencies, and license policy."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pack_export


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=pack_export.repository_root(),
        help="repository root; defaults to the parent of eng/",
    )
    args = parser.parse_args(argv)
    problems = pack_export.check_policy(args.root.expanduser().resolve())

    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1

    print("policy checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
