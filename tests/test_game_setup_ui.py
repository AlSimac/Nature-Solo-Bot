"""Tests for persisted desktop UI preferences."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from openpyxl import Workbook, load_workbook
from src.nature_solo_bot.analysis import TraitCombinationStats
from src.nature_solo_bot.analysis.spreadsheet_export import analysis_report_title
from src.nature_solo_bot.cli.analyze_traits import run_analysis
from src.nature_solo_bot.cli.game_setup_ui import (
    _DEFAULT_OUTPUT_FOLDER,
    _analysis_directories,
    _create_run_folder,
    _latest_simulations_directory,
    _load_last_output_folder,
    _save_last_output_folder,
    _write_run_settings,
)
from src.nature_solo_bot.game.model.state import Difficulty


class GameSetupUiTest(unittest.TestCase):
    def test_analysis_titles_include_promo_run_marker(self):
        report_name = "Trait Combinations"
        self.assertEqual(
            analysis_report_title(
                report_name,
                Path("Simulation_NAT_promos_diff3_1") / "simulations",
            ),
            "Trait Combinations (NAT_promo_diff3)",
        )
        self.assertEqual(
            analysis_report_title(
                report_name,
                Path("Simulation_NAT_diff3_1") / "simulations",
            ),
            "Trait Combinations (NAT_diff3)",
        )

    def test_output_folder_defaults_when_no_preference_exists(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            settings_file = Path(temporary_directory) / "settings" / "output.txt"

            output_folder = _load_last_output_folder(settings_file)

        self.assertEqual(output_folder, str(_DEFAULT_OUTPUT_FOLDER))

    def test_output_folder_is_remembered_between_launches(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            settings_file = Path(temporary_directory) / "settings" / "output.txt"
            selected_folder = Path(temporary_directory) / "game-logs"

            _save_last_output_folder(str(selected_folder), settings_file)
            output_folder = _load_last_output_folder(settings_file)

        self.assertEqual(output_folder, str(selected_folder.resolve()))

    # ELEPHANT_GRAVEYARD
    def test_run_settings_are_written_in_parent_of_simulations_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_folder = Path(temporary_directory) / "Simulation_BAG_diff4_1"
            simulations_folder = run_folder / "simulations"
            simulations_folder.mkdir(parents=True)

            settings_path = _write_run_settings(
                simulations_folder,
                game_count=25,
                difficulty="Hard",
                modules=["bamboo_grove"],
                nature_promo=True,
                promo_modules=["bamboo_grove"],
                output_folder=Path(temporary_directory),
                minimodules=["Elephant Graveyard"],
            )
            settings = settings_path.read_text(encoding="utf-8")

        self.assertEqual(settings_path, run_folder / "run_settings.md")
        self.assertIn("- Number of games: 25", settings)
        self.assertIn("- Difficulty: Hard", settings)
        self.assertIn("- Starting seed: 1", settings)
        self.assertIn("- Nature (Core) Promo cards: Enabled", settings)
        self.assertIn("- Run folder: `Simulation_BAG_diff4_1`", settings)
        self.assertIn("- `bamboo_grove`", settings)
        self.assertIn("- `Elephant Graveyard`", settings)
        self.assertIn(f"- Simulation logs folder: `{simulations_folder}`", settings)

    def test_analysis_uses_run_analysis_folder(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_folder = Path(temporary_directory) / "Simulation_BAG_diff3_1"
            simulations_folder = run_folder / "simulations"
            simulations_folder.mkdir(parents=True)

            logs, analysis = _analysis_directories(str(run_folder))
            logs_from_simulations, analysis_from_simulations = _analysis_directories(
                str(simulations_folder)
            )

        self.assertEqual(logs, simulations_folder.resolve())
        self.assertEqual(logs_from_simulations, simulations_folder.resolve())
        self.assertEqual(analysis, (run_folder / "analysis").resolve())
        self.assertEqual(analysis_from_simulations, (run_folder / "analysis").resolve())

    def test_latest_simulations_directory_uses_most_recently_updated_run(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_folder = Path(temporary_directory)
            older_simulations = (
                output_folder / "Simulation_BAG_diff3_1" / "simulations"
            )
            newer_simulations = (
                output_folder / "Simulation_NAT_diff4_1" / "simulations"
            )
            older_simulations.mkdir(parents=True)
            newer_simulations.mkdir(parents=True)
            os.utime(older_simulations, (1, 1))
            os.utime(newer_simulations, (2, 2))
            (output_folder / "not-a-run").mkdir()

            latest_simulations = _latest_simulations_directory(output_folder)

        self.assertEqual(latest_simulations, newer_simulations.resolve())

    def test_latest_simulations_directory_is_none_without_runs(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_folder = Path(temporary_directory)
            (output_folder / "not-a-run").mkdir()

            latest_simulations = _latest_simulations_directory(output_folder)

        self.assertIsNone(latest_simulations)

    def test_run_folder_number_increments_per_module_and_difficulty(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_folder = Path(temporary_directory)

            first = _create_run_folder(
                output_folder,
                ["bamboo_grove"],
                Difficulty.HARD,
            )
            second = _create_run_folder(
                output_folder,
                ["bamboo_grove"],
                Difficulty.HARD,
            )
            other_difficulty = _create_run_folder(
                output_folder,
                ["bamboo_grove"],
                Difficulty.EASY,
            )
            core_only = _create_run_folder(
                output_folder,
                [],
                Difficulty.MEDIUM,
            )
            module_with_minimodule = _create_run_folder(
                output_folder,
                ["bamboo_grove"],
                Difficulty.HARD,
                ["Elephant Graveyard"],
            )
            minimodule_only = _create_run_folder(
                output_folder,
                [],
                Difficulty.MEDIUM,
                ["Elephant Graveyard"],
            )

        self.assertEqual(first.name, "Simulation_BAG_diff4_1")
        self.assertEqual(second.name, "Simulation_BAG_diff4_2")
        self.assertEqual(other_difficulty.name, "Simulation_BAG_diff2_1")
        self.assertEqual(core_only.name, "Simulation_NAT_diff3_1")
        self.assertEqual(module_with_minimodule.name, "Simulation_BAG_ELG_diff4_1")
        self.assertEqual(minimodule_only.name, "Simulation_NAT_ELG_diff3_1")

    def test_run_folder_names_include_promos_when_any_deck_uses_them(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            output_folder = Path(temporary_directory)

            nature_promo = _create_run_folder(
                output_folder,
                [],
                Difficulty.MEDIUM,
                nature_promo=True,
            )
            module_promo = _create_run_folder(
                output_folder,
                ["bamboo_grove"],
                Difficulty.HARD,
                promo_modules=["bamboo_grove"],
            )
            core_only = _create_run_folder(
                output_folder,
                [],
                Difficulty.MEDIUM,
            )

        self.assertEqual(nature_promo.name, "Simulation_NAT_promos_diff3_1")
        self.assertEqual(module_promo.name, "Simulation_BAG_promos_diff4_1")
        self.assertEqual(core_only.name, "Simulation_NAT_diff3_1")

    def test_run_analysis_creates_each_selected_report(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            run_directory = Path(temporary_directory) / "Simulation_NAT_diff3_1"
            folder = run_directory / "simulations"
            folder.mkdir(parents=True)
            output_directory = run_directory / "analysis"
            output_directory.mkdir()
            old_workbook = Workbook()
            old_workbook.active.title = "Trait Combinations (NAT_diff3)"
            old_workbook.create_sheet("Trait Combinations")
            old_workbook.save(output_directory / "trait_combinations.xlsx")
            old_workbook.close()
            (folder / "gamelog_2_test.log").write_text("", encoding="utf-8")
            analyses = (
                "trait_assignments",
                "food_by_trait",
                "trait_combinations",
                "solo_species",
                "trait_performance",
            )

            def fake_parse_counts(options):
                if options.trait_combinations:
                    return {
                        ("Fast",): TraitCombinationStats(
                            species_rounds_present=2,
                            times_extinct=0,
                            total_food=4,
                            total_population_at_start_of_feeding=3,
                        )
                    }
                return {}

            with patch(
                "src.nature_solo_bot.cli.analyze_traits._parse_counts",
                side_effect=fake_parse_counts,
            ):
                progress = []
                reports = run_analysis(
                    folder,
                    output_directory,
                    analyses,
                    progress_callback=lambda completed, total: progress.append(
                        (completed, total)
                    ),
                )

            self.assertEqual(
                [report.name for report in reports],
                [
                    "trait_assignment_counts.xlsx",
                    "trait_food_by_round.xlsx",
                    "trait_combinations.xlsx",
                    "solo_species_stats.xlsx",
                    "trait_performance.xlsx",
                ],
            )
            self.assertTrue(all(report.is_file() for report in reports))
            workbook = load_workbook(output_directory / "trait_combinations.xlsx")
            worksheet = workbook.active
            self.assertEqual(
                worksheet["A1"].value,
                "Trait Combinations (NAT_diff3)",
            )
            last_column = worksheet.cell(
                row=2,
                column=worksheet.max_column,
            ).column_letter
            self.assertEqual(
                worksheet.auto_filter.ref,
                f"A2:{last_column}{worksheet.max_row}",
            )
            self.assertEqual(worksheet.freeze_panes, "A3")
            workbook.close()
            workbook = load_workbook(output_directory / "trait_combinations.xlsx")
            self.assertEqual(len(workbook.worksheets), 4)
            self.assertTrue(
                any("Drop One Comparisons" in sheet.title for sheet in workbook.worksheets)
            )
            self.assertTrue(
                any("Removed Trait Averages" in sheet.title for sheet in workbook.worksheets)
            )
            self.assertTrue(
                any("Pair Averages" in sheet.title for sheet in workbook.worksheets)
            )
            workbook.close()
            self.assertEqual(
                progress,
                [(1, 5), (2, 5), (3, 5), (4, 5), (5, 5)],
            )


if __name__ == "__main__":
    unittest.main()
