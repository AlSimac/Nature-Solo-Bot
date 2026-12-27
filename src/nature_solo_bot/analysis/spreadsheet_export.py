"""Export analysis CSV data as Google Sheets-compatible Excel workbooks."""

import csv
import re
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

_RUN_FOLDER = re.compile(
    r"^Simulation_(?P<modules>.+?)(?:_promos)?_?diff(?P<difficulty>\d+)_\d+$",
    re.IGNORECASE,
)


def analysis_report_title(report_name: str, context_path: Path) -> str:
    """Include the simulation's module trigram and difficulty code when available."""
    for directory in (context_path, *context_path.parents):
        match = _RUN_FOLDER.fullmatch(directory.name)
        if match:
            run_code = f"{match['modules']}_diff{match['difficulty']}"
            return f"{report_name} ({run_code})"
    return report_name


def _spreadsheet_value(value: str) -> tuple[int | float | str | None, str | None]:
    if not value:
        return None, None
    if value.endswith("%"):
        try:
            precision = len(value[:-1].partition(".")[2])
            number_format = "0" if precision == 0 else f"0.{'0' * precision}"
            return float(value[:-1]) / 100, f"{number_format}%"
        except ValueError:
            return value, None
    try:
        return int(value), None
    except ValueError:
        try:
            number_format = None
            if "." in value:
                number_format = f"0.{'0' * len(value.rpartition('.')[2])}"
            return float(value), number_format
        except ValueError:
            return value, None


def export_csv_as_spreadsheet(
    csv_path: Path,
    spreadsheet_path: Path,
    *,
    title: str,
) -> Path:
    """Write CSV rows to a formatted spreadsheet with a filter on every column."""
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = re.sub(r"[\\/*?:\[\]]", " ", title)[:31] or "Analysis"
    worksheet.freeze_panes = "A3"

    with csv_path.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.reader(input_file)
        headers = next(reader, None)
        if not headers:
            raise ValueError(f"No report columns found in {csv_path}")

        worksheet.cell(row=1, column=1, value=title)
        if len(headers) > 1:
            worksheet.merge_cells(
                start_row=1,
                start_column=1,
                end_row=1,
                end_column=len(headers),
            )
        title_cell = worksheet.cell(row=1, column=1)
        title_cell.font = Font(bold=True, size=14, color="FFFFFF")
        title_cell.fill = PatternFill("solid", fgColor="355E3B")
        title_cell.alignment = Alignment(vertical="center")
        worksheet.row_dimensions[1].height = 24

        for column, header in enumerate(headers, start=1):
            cell = worksheet.cell(row=2, column=column, value=header)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="4F7942")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        worksheet.row_dimensions[2].height = 30

        for row_number, row in enumerate(reader, start=3):
            for column, value in enumerate(row, start=1):
                cell_value, number_format = _spreadsheet_value(value)
                cell = worksheet.cell(row=row_number, column=column, value=cell_value)
                if number_format is not None:
                    cell.number_format = number_format

        last_column = get_column_letter(len(headers))
        worksheet.auto_filter.ref = f"A2:{last_column}{max(2, worksheet.max_row)}"
        for column, header in enumerate(headers, start=1):
            longest_value = max(
                (
                    len(str(worksheet.cell(row=row, column=column).value or ""))
                    for row in range(2, worksheet.max_row + 1)
                ),
                default=0,
            )
            worksheet.column_dimensions[get_column_letter(column)].width = min(
                max(len(header), longest_value) + 2,
                45,
            )

    spreadsheet_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(spreadsheet_path)
    return spreadsheet_path
