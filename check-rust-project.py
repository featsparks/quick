#!/usr/bin/env python3

"""Checks that the given `rust-project.json` (the file that `make rust-analyzer`
generates for rust-analyzer) is valid JSON and lists the given crates, e.g. a
few that every kernel version has, since `make` succeeding only shows that the
file was written.
"""

import json
import sys

def main():
    if len(sys.argv) < 3:
        sys.exit("usage: check-rust-project.py RUST_PROJECT_JSON CRATE...")
    path, expected = sys.argv[1], sys.argv[2:]

    with open(path) as file:
        try:
            project = json.load(file)
        except json.JSONDecodeError as error:
            sys.exit(f"check-rust-project.py: error: `{path}` is not valid JSON: {error}")

    names = {crate["display_name"] for crate in project["crates"]}
    missing = [name for name in expected if name not in names]
    if missing:
        sys.exit(f"check-rust-project.py: error: `{path}` does not list the crate(s) {', '.join(missing)}")
    print(f"check-rust-project.py: `{path}` lists {len(names)} crates, including {', '.join(expected)}")

if __name__ == "__main__":
    main()
