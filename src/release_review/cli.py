import argparse
import sys
from pathlib import Path

from .inputs import InputError, read_review, read_scan
from .report import render_report


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a local release review from SARIF.")
    parser.add_argument("scan", type=Path, help="path to a supported SARIF 2.1.0 export")
    parser.add_argument("--review", type=Path, help="optional JSON review decisions")
    parser.add_argument("--output", type=Path, help="write UTF-8 Markdown to a new file")
    args = parser.parse_args()

    try:
        scan = read_scan(args.scan)
        decisions = read_review(args.review, scan) if args.review else {}
        report = render_report(scan, decisions)
        if args.output:
            with args.output.open("x", encoding="utf-8", newline="\n") as output:
                output.write(report)
        else:
            sys.stdout.buffer.write(report.encode("utf-8"))
    except InputError as error:
        parser.exit(2, f"{parser.prog}: {error}\n")
    except OSError as error:
        parser.exit(1, f"{parser.prog}: output failed: {error.strerror}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
