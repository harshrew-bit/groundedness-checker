from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .checker import check_answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Check whether answer claims are grounded in a reference document.")
    parser.add_argument("--reference", required=True, help="Path to the reference document")
    parser.add_argument("--answer", required=True, help="Path to the AI-generated answer")
    args = parser.parse_args()

    try:
        reference = Path(args.reference).read_text(encoding="utf-8")
        answer = Path(args.answer).read_text(encoding="utf-8")
    except FileNotFoundError as error:
        print(f"Error: file not found: {error.filename}", file=sys.stderr)
        raise SystemExit(2)
    results = check_answer(reference, answer)

    if not results:
        print("No claims found in the answer.")
        return
    for index, result in enumerate(results, start=1):
        print(f"Claim {index}: {result.claim}")
        print(f"Verdict: {result.verdict}")
        evidence_label = "Evidence" if result.verdict != "UNSUPPORTED" else "Closest reference text"
        print(f"{evidence_label}: {' | '.join(result.evidence) if result.evidence else 'none'}")
        print(f"Reason: {result.reason}")
        if index != len(results):
            print()


if __name__ == "__main__":
    main()
