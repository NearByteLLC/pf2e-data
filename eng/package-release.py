#!/usr/bin/env -S uv run --script --locked
# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml==6.0.2"]
# ///
"""Build the files a release publishes, from the authored YAML, into one directory.

The files are every ORC pack, the presentation index, LICENSE, NOTICE.md and SHA256SUMS. Nothing is
read from export/. Pass ``--tag`` to check that the tag names the packs' packVersion; the release
workflow does. This script publishes nothing.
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
        type=Path,
        default=pack_export.repository_root(),
        help="repository root; defaults to the parent of eng/",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="directory to write, empty or absent; defaults to dist/ under the root",
    )
    parser.add_argument(
        "--tag",
        default=None,
        help="release tag to check against the packs, as <packVersion>.<build>",
    )
    args = parser.parse_args(argv)
    root = args.root.expanduser().resolve()
    output = (root / "dist") if args.out is None else args.out.expanduser().resolve()

    try:
        pack_export.write_release(root, output, args.tag)
    except pack_export.PackError as error:
        print(f"package-release: {error}", file=sys.stderr)
        return 1

    print(f"package-release: wrote {output}")
    sys.stdout.write((output / pack_export.RELEASE_CHECKSUMS).read_text(encoding="utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
