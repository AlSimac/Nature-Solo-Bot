"""Compare trait combinations with their one-trait-smaller subsets."""

import argparse
import csv
import tempfile
from pathlib import Path

from openpyxl import load_workbook

from ..analysis.spreadsheet_export import (
    analysis_report_title,
    export_csv_as_spreadsheet,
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
        "input_csv",
        type=Path,
        help="trait-combinations CSV or XLSX report produced by analyze_traits",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "detailed-comparison XLSX path; defaults to "
            "<input>_drop_one_comparisons.xlsx; removed-trait and trait-pair "
            "average workbooks are also created beside the input"
        ),
    )
    options = parser.parse_args()
    output_spreadsheet = (
        options.output.with_suffix(".xlsx")
        if options.output
        else options.input_csv.with_name(
            f"{options.input_csv.stem}_drop_one_comparisons.xlsx"
        )
    )
    try:
        with tempfile.TemporaryDirectory(prefix="nature-comparison-") as directory:
            temporary_directory = Path(directory)
            input_csv = temporary_directory / f"{options.input_csv.stem}.csv"
            if options.input_csv.suffix.casefold() == ".xlsx":
                workbook = load_workbook(options.input_csv, read_only=True, data_only=True)
                try:
                    worksheet = workbook.active
                    with input_csv.open("w", encoding="utf-8", newline="") as output_file:
                        writer = csv.writer(output_file)
                        for row in worksheet.iter_rows(min_row=2, values_only=True):
                            writer.writerow("" if value is None else value for value in row)
                finally:
                    workbook.close()
            else:
                with options.input_csv.open(encoding="utf-8-sig", newline="") as input_file:
                    with input_csv.open("w", encoding="utf-8", newline="") as output_file:
                        output_file.write(input_file.read())

            comparison_csv = temporary_directory / f"{output_spreadsheet.stem}.csv"
            csv_paths = write_trait_combination_comparison(input_csv, comparison_csv)
            output_paths = []
            for index, csv_path in enumerate(csv_paths):
                if index == 0:
                    spreadsheet_path = output_spreadsheet
                else:
                    suffix = (
                        "_removed_trait_averages.xlsx"
                        if index == 1
                        else "_pair_averages.xlsx"
                    )
                    spreadsheet_path = options.input_csv.with_name(
                        f"{options.input_csv.stem}{suffix}"
                    )
                title = analysis_report_title(
                    csv_path.stem.replace("_", " ").title(),
                    options.input_csv,
                )
                output_paths.append(
                    export_csv_as_spreadsheet(
                        csv_path,
                        spreadsheet_path,
                        title=title,
                    )
                )
    except (OSError, ValueError) as error:
        parser.error(str(error))

    for output_path in output_paths:
        print(f"Spreadsheet saved to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
