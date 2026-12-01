"""Run from the repository root or invoke this script by absolute path."""

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from packages.incident_analysis import CsvInputError, analyze, write_csv


def print_summary(summary):
    divider = "=" * 58
    print(divider)
    print("  TRACKFLOW | INCIDENT REPORT ANALYSIS")
    print(divider)
    for label, key in (("Total records", "total"), ("Valid records", "valid"), ("Invalid records", "invalid")):
        print(f"  {label:<39}{summary[key]:>8,}")

    print("\nINVALID RECORDS")
    for issue in summary["invalid_reasons"]:
        print(f"  {issue['label']:<39}{issue['count']:>8,}")
    if not summary["invalid_reasons"]:
        print("  No invalid records.")

    valid = summary["valid"]
    for title, key in (("CATEGORY", "categories"), ("STATUS", "statuses"), ("COUNTRY", "countries")):
        print(f"\nBREAKDOWN BY {title}")
        for name, count in summary[key].items():
            percent = count / valid if valid else 0
            print(f"  {name:<31}{count:>8,}  {percent:>7.1%}")

    satisfaction = summary["satisfaction"]
    average = satisfaction["average"]
    print("\nSATISFACTION | CLOSED INCIDENTS")
    print(f"  Scored incidents: {satisfaction['scored']:,} of {summary['statuses']['CLOSED']:,}")
    print(f"  Average score: {average:.2f} / 5.00" if average is not None else "  Average score: unavailable")
    print("  Score counts: " + "  |  ".join(
        f"{score}: {count:,}" for score, count in satisfaction["scores"].items()
    ))
    print(divider)


def main():
    parser = argparse.ArgumentParser(description="Analyze a TrackFlow incident CSV locally.")
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()
    try:
        with args.csv_path.open(encoding="utf-8-sig", newline="") as stream:
            summary = analyze(stream)
    except CsvInputError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    except OSError:
        print("Error: Could not open or read the input CSV.", file=sys.stderr)
        return 1

    print_summary(summary)
    try:
        choice = input("Export results to CSV? [y / n]: ").strip().lower()
    except EOFError:
        return 0
    if choice == "y":
        try:
            with Path("results.csv").open("w", encoding="utf-8", newline="") as stream:
                write_csv(stream, summary)
        except OSError:
            print("Error: Could not write results.csv.", file=sys.stderr)
            return 1
        print("Saved results.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
