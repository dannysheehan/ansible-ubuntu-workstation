"""Check installer bytes without running them. Write only a reviewed digest."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys

import yaml

CATALOG = Path(__file__).resolve().parents[1] / "vars/main.yml"


def main():
    original = CATALOG.read_text()
    catalog = yaml.safe_load(original)["ai_tools_catalog"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", choices=catalog)
    parser.add_argument("--reviewed-sha256")
    args = parser.parse_args()
    if args.reviewed_sha256 is not None and not (
        args.tool and re.fullmatch("[0-9a-f]{64}", args.reviewed_sha256)
    ):
        parser.error("specify one tool and a reviewed SHA-256")
    clean = True
    for name, spec in catalog.items():
        if args.tool and name != args.tool:
            continue
        try:
            data = subprocess.check_output(
                [
                    "curl",
                    "-qfsSL",
                    "--proto",
                    "=https",
                    "--max-time",
                    "60",
                    "--retry",
                    "2",
                    "--max-filesize",
                    "2097152",
                    spec["url"],
                ]
            )
        except subprocess.CalledProcessError:
            print(f"{name}: download failed")
            clean = False
            continue
        digest = hashlib.sha256(data).hexdigest()
        if args.reviewed_sha256 and digest != args.reviewed_sha256:
            sys.exit("Reviewed digest differs from the current download")
        if digest == spec["checksum"]:
            print(f"{name}: verified")
        elif args.reviewed_sha256:
            if original.count(spec["checksum"]) != 1:
                sys.exit("Ambiguous catalog digest")
            CATALOG.write_text(original.replace(spec["checksum"], digest))
            print(f"{name}: recorded reviewed digest {digest}")
        else:
            print(f"{name}: review {spec['url']} before accepting SHA-256 {digest}")
            clean = False
    return int(not clean)


if __name__ == "__main__":
    sys.exit(main())
