"""Compare trait combinations with their one-trait-smaller subsets."""

import argparse
import csv
import tempfile
from pathlib import Path

from openpyxl import load_workbook

from ..analysis.spreadsheet_export import (
    analysis_report_title,
    export_csv_reports_as_spreadsheet,
)
from ..analysis.trait_combination_comparison import (
    write_trait_combination_comparison,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Compare each trait combination in a report with combinations "
            "formed by removing one trait."
        )
    )
    parser.add_argument(
        "input_report",
        type=Path,
        help="trait-combinations CSV or XLSX report produced by analyze_traits",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "combined XLSX path; defaults to the input workbook, or "
            "<input>.xlsx for a CSV input"
        ),
    )
    options = parser.parse_args()
    input_report = options.input_report
    output_spreadsheet = options.output.with_suffix(".xlsx") if options.output else (
        input_report
        if input_report.suffix.casefold() == ".xlsx"
        else input_report.with_suffix(".xlsx")
    )
    try:
        with tempfile.TemporaryDirectory(prefix="nature-comparison-") as directory:
            temporary_directory = Path(directory)
            input_csv = temporary_directory / f"{input_report.stem}.csv"
            if input_report.suffix.casefold() == ".xlsx":
                workbook = load_workbook(input_report, read_only=True, data_only=True)
                try:
                    worksheet = next(
                        (
                            sheet
                            for sheet in workbook.worksheets
                            if "trait_combination"
                            in {
                                value
                                for value in next(
                                    sheet.iter_rows(
                                        min_row=2,
                                        max_row=2,
                                        values_only=True,
                                    ),
                                    (),
                                )
                            }
                        ),
                        None,
                    )
                    if worksheet is None:
                        raise ValueError(
                            f"No trait-combinations worksheet found in {input_report}"
                        )
                    with input_csv.open("w", encoding="utf-8", newline="") as output_file:
                        writer = csv.writer(output_file)
                        for row in worksheet.iter_rows(min_row=2, values_only=True):
                            writer.writerow("" if value is None else value for value in row)
                finally:
                    workbook.close()
            else:
                with input_report.open(encoding="utf-8-sig", newline="") as input_file:
                    with input_csv.open("w", encoding="utf-8", newline="") as output_file:
                        output_file.write(input_file.read())

            comparison_csv = temporary_directory / "drop_one_comparisons.csv"
            csv_paths = write_trait_combination_comparison(input_csv, comparison_csv)
            reports = []
            if input_report.suffix.casefold() != ".xlsx":
                reports.append(
                    (
                        input_csv,
                        analysis_report_title(
                            input_report.stem.replace("_", " ").title(),
                            input_report,
                        ),
                    )
                )
            reports.extend(
                (
                    csv_path,
                    analysis_report_title(
                        csv_path.stem.replace("_", " ").title(),
                        input_report,
                    ),
                )
                for csv_path in csv_paths
            )
            export_csv_reports_as_spreadsheet(
                reports,
                output_spreadsheet,
                source_workbook=(
                    input_report
                    if input_report.suffix.casefold() == ".xlsx"
                    else None
                ),
            )
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print(f"Spreadsheet saved to {output_spreadsheet}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
