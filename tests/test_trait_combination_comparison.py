"""Tests for comparing trait combinations with one-trait-smaller subsets."""

import csv
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import load_workbook
from src.nature_solo_bot.analysis.spreadsheet_export import export_csv_as_spreadsheet
from src.nature_solo_bot.analysis.trait_combination_comparison import (
    write_trait_combination_comparison,
)
from src.nature_solo_bot.cli.compare_trait_combinations import main as compare_main


class TraitCombinationComparisonTest(unittest.TestCase):
    def test_writes_drop_one_comparisons_and_deltas(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            input_csv = root / "trait_combinations.csv"
            output_csv = root / "comparisons.csv"
            averages_csv = root / "trait_combinations_removed_trait_averages.csv"
            pair_averages_csv = root / "trait_combinations_pair_averages.csv"
            input_csv.write_text(
                "\n".join(
                    (
                        "trait_combination,species_rounds_present,times_extinct,"
                        "total_food,total_population_at_start_of_feeding",
                        "No traits,10,1,20,30",
                        "Fast,20,2,50,40",
                        "Fast + Social,5,1,20,10",
                        "Fast + Fast,3,1,6,8",
                        "Fast + Fast + Social,4,0,16,12",
                        "Fast + Social + Tusked,3,0,15,15",
                        "Fast + Tusked,2,1,5,4",
                    )
                )
                + "\n",
                encoding="utf-8",
            )

            output_paths = write_trait_combination_comparison(input_csv, output_csv)
            with output_csv.open(encoding="utf-8", newline="") as report_file:
                report_rows = list(csv.DictReader(report_file))
            with averages_csv.open(encoding="utf-8", newline="") as report_file:
                average_reader = csv.DictReader(report_file)
                average_header = average_reader.fieldnames
                average_rows = list(average_reader)
            with pair_averages_csv.open(encoding="utf-8", newline="") as report_file:
                pair_rows = list(csv.DictReader(report_file))

        self.assertEqual(output_paths, (output_csv, averages_csv, pair_averages_csv))
        full_combo_rows = {
            row["removed_trait"]: row
            for row in report_rows
            if row["combination"] == "Fast + Fast + Social"
        }
        self.assertEqual(set(full_combo_rows), {"Fast", "Social"})
        self.assertEqual(
            full_combo_rows["Fast"]["subset_combination"],
            "Fast + Social",
        )
        self.assertEqual(
            full_combo_rows["Fast"]["average_food_difference"],
            "0.0000",
        )
        self.assertEqual(
            full_combo_rows["Social"]["subset_combination"],
            "Fast + Fast",
        )
        self.assertEqual(
            full_combo_rows["Social"]["average_food_difference"],
            "2.0000",
        )
        self.assertEqual(
            full_combo_rows["Social"]["extinction_rate_difference"],
            "-33.3333%",
        )
        double_fast = next(
            row
            for row in report_rows
            if row["combination"] == "Fast + Fast"
            and row["removed_trait"] == "Fast"
        )
        self.assertEqual(double_fast["extinction_rate_difference"], "23.3333%")

        missing_subset = next(
            row
            for row in report_rows
            if row["combination"] == "Fast + Tusked"
            and row["removed_trait"] == "Fast"
        )
        self.assertEqual(missing_subset["comparison_status"], "subset_missing")
        self.assertEqual(missing_subset["subset_species_rounds"], "")
        self.assertEqual(
            average_header,
            [
                "removed_trait",
                "comparison_count",
                "available_comparison_count",
                "missing_subset_count",
                "mean_average_food_difference",
                "mean_extinction_rate_difference",
                "mean_food_per_starting_population_difference",
            ],
        )
        fast_average = next(row for row in average_rows if row["removed_trait"] == "Fast")
        self.assertEqual(fast_average["comparison_count"], "6")
        self.assertEqual(fast_average["available_comparison_count"], "3")
        self.assertEqual(fast_average["missing_subset_count"], "3")
        self.assertEqual(fast_average["mean_average_food_difference"], "0.0000")
        self.assertEqual(
            fast_average["mean_extinction_rate_difference"],
            "1.1111%",
        )
        pair_average = next(
            row for row in pair_rows if row["trait_pair"] == "Fast + Social"
        )
        self.assertEqual(pair_average["comparison_count"], "2")
        self.assertEqual(pair_average["mean_average_food_difference"], "0.5000")
        self.assertEqual(
            pair_average["mean_extinction_rate_difference"],
            "-20.0000%",
        )
        self.assertEqual(
            pair_average["mean_food_per_starting_population_difference"],
            "-0.8333",
        )
        repeated_pair = next(
            row for row in pair_rows if row["trait_pair"] == "Fast + Fast"
        )
        self.assertEqual(repeated_pair["comparison_count"], "1")

    def test_refuses_to_overwrite_input_csv(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_csv = Path(temporary_directory) / "trait_combinations.csv"
            input_csv.write_text(
                "trait_combination,species_rounds_present,times_extinct,"
                "total_food,total_population_at_start_of_feeding\n"
                "Fast,1,0,1,1\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "different from the input"):
                write_trait_combination_comparison(input_csv, input_csv)

    def test_cli_writes_filtered_spreadsheets_from_xlsx_input(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_directory = Path(temporary_directory) / "Simulation_NAT_diff3_1"
            analysis_directory = run_directory / "analysis"
            analysis_directory.mkdir(parents=True)
            csv_path = Path(temporary_directory) / "trait_combinations.csv"
            csv_path.write_text(
                "trait_combination,species_rounds_present,times_extinct,total_food,"
                "total_population_at_start_of_feeding\n"
                "No traits,10,1,20,30\n"
                "Fast,20,2,50,40\n",
                encoding="utf-8",
            )
            input_spreadsheet = analysis_directory / "trait_combinations.xlsx"
            export_csv_as_spreadsheet(
                csv_path,
                input_spreadsheet,
                title="Trait Combinations (NAT_diff3)",
            )

            with patch(
                "sys.argv",
                ["compare_trait_combinations", str(input_spreadsheet)],
            ):
                self.assertEqual(compare_main(), 0)

            self.assertTrue(input_spreadsheet.is_file())
            workbook = load_workbook(input_spreadsheet, data_only=True)
            self.assertEqual(
                set(workbook.sheetnames),
                {
                    "Trait Combinations",
                    "Drop One Comparisons",
                    "Removed Trait Averages",
                    "Pair Averages",
                },
            )
            worksheet = workbook["Drop One Comparisons"]
            self.assertEqual(
                worksheet["A1"].value,
                "Drop One Comparisons (NAT_diff3)",
            )
            self.assertEqual(worksheet.auto_filter.ref, "A2:O3")
            self.assertEqual(worksheet.freeze_panes, "A3")
            headers = {
                cell.value: cell.column
                for cell in worksheet[2]
            }
            self.assertEqual(
                worksheet.cell(
                    row=3,
                    column=headers["combination_average_food_per_species_round"],
                ).number_format,
                "0.###",
            )
            self.assertEqual(
                worksheet.cell(
                    row=3,
                    column=headers["combination_extinction_rate"],
                ).number_format,
                "0.###%",
            )
            workbook.close()


if __name__ == "__main__":
    unittest.main()
