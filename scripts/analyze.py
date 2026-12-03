#!/usr/bin/env python3
"""
Brasaland Incident Report Analyzer CLI
Phase 1: CSV validation and statistical analysis
Uses shared analysis module for backend compatibility
"""

import csv
import sys
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from shared.brasaland_analysis import (
    analyze_csv_file,
    format_analysis_output,
    result_to_csv_rows
)


def export_to_csv(result, output_filepath: str):
    """Export analysis results to CSV"""
    try:
        rows = result_to_csv_rows(result)
        with open(output_filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerows(rows)
        print(f"✓ Results exported to {output_filepath}")
    except Exception as e:
        print(f"Error exporting to CSV: {e}", file=sys.stderr)


def main():
    """Main entry point"""
    if len(sys.argv) != 2:
        print("Usage: python analyze.py <csv_file_path>", file=sys.stderr)
        sys.exit(1)

    filepath = Path(sys.argv[1])

    # Analyze CSV
    result, error = analyze_csv_file(str(filepath))

    if error and result.total_records == 0:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

    # Print formatted output
    output = format_analysis_output(result, str(filepath))
    print(output)

    # Prompt for CSV export
    while True:
        response = input("Export results to CSV? [y / n]: ").strip().lower()
        if response in ['y', 'yes']:
            output_filepath = filepath.parent / 'results.csv'
            export_to_csv(result, str(output_filepath))
            break
        elif response in ['n', 'no']:
            print("Export skipped.")
            break
        else:
            print("Please enter 'y' or 'n'.")


if __name__ == '__main__':
    main()
