"""Export analysis CSV data as Google Sheets-compatible Excel workbooks."""

import csv
import re
from collections.abc import Sequence
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

_RUN_FOLDER = re.compile(
    r"^Simulation_(?P<modules>.+?)(?P<promo>_promos?)?_?diff(?P<difficulty>\d+)_\d+$",
    re.IGNORECASE,
)
_DECIMAL_FORMAT = "0.###"
_PERCENT_FORMAT = "0.###%"


def analysis_report_title(report_name: str, context_path: Path) -> str:
    """Include the simulation's module trigram and difficulty code when available."""
    for directory in (context_path, *context_path.parents):
        match = _RUN_FOLDER.fullmatch(directory.name)
        if match:
            promo_code = "_promo" if match["promo"] else ""
            run_code = f"{match['modules']}{promo_code}_diff{match['difficulty']}"
            return f"{report_name} ({run_code})"
    return report_name


def _spreadsheet_value(value: str) -> tuple[int | float | str | None, str | None]:
    if not value:
        return None, None
    if value.endswith("%"):
        try:
            return float(value[:-1]) / 100, _PERCENT_FORMAT
        except ValueError:
            return value, None
    try:
        return int(value), None
    except ValueError:
        try:
            number_format = _DECIMAL_FORMAT if "." in value else None
            return float(value), number_format
        except ValueError:
            return value, None


def export_csv_as_spreadsheet(
    csv_path: Path,
    spreadsheet_path: Path,
    *,
    title: str,
) -> Path:
    """Write one CSV report to a formatted spreadsheet."""
    return export_csv_reports_as_spreadsheet(
        ((csv_path, title),),
        spreadsheet_path,
    )


def export_csv_reports_as_spreadsheet(
    reports: Sequence[tuple[Path, str]],
    spreadsheet_path: Path,
    *,
    source_workbook: Path | None = None,
) -> Path:
    """Write reports to separate worksheets, preserving an optional source workbook."""
    if source_workbook is not None and source_workbook.exists():
        workbook = load_workbook(source_workbook)
    else:
        workbook = Workbook()
    used_titles = set(workbook.sheetnames)
    if len(workbook.sheetnames) == 1 and workbook.sheetnames[0] == "Sheet":
        workbook.remove(workbook["Sheet"])

    for csv_path, title in reports:
        sheet_label = title.partition(" (")[0]
        sheet_label = re.sub(r"^Trait Combinations\s+", "", sheet_label)
        worksheet_title = re.sub(r"[\\/*?:\[\]]", " ", sheet_label)[:31] or "Analysis"
        if worksheet_title in used_titles:
            workbook.remove(workbook[worksheet_title])
            used_titles.remove(worksheet_title)
        worksheet = workbook.create_sheet(worksheet_title)
        used_titles.add(worksheet_title)
        _write_report_worksheet(worksheet, csv_path, title)

    spreadsheet_path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(spreadsheet_path)
    return spreadsheet_path


def _write_report_worksheet(worksheet, csv_path: Path, title: str) -> None:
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
