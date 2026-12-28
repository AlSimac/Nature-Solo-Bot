"""Tests for module-specific report data."""

import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from src.nature_solo_bot.analysis import GameLogger, ModuleDataParser
from src.nature_solo_bot.cli.analyze_traits import run_analysis
from src.nature_solo_bot.engine.game_engine import GameEngine
from src.nature_solo_bot.game.model.state import Difficulty


class ModuleDataTest(unittest.TestCase):
    def test_module_data_report_counts_graveyard_additions_and_eaten_meat(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_directory = Path(temporary_directory) / "simulations"
            log_directory.mkdir()
            (log_directory / "gamelog_1.log").write_text(
                "\n".join(
                    (
                        "Minimodules: Elephant Graveyard",
                        "Elephant Graveyard: 0 meat",
                        "Elephant Graveyard after adaptation: 3 meat",
                        "ROUND 1 - FEEDING",
                        "  Rani turn: S1 ate 1 meat food (Elephant Graveyard); "
                        "S2 ate 1 meat food (Elephant Graveyard)",
                        "Elephant Graveyard after feeding: 1 meat",
                        "S1 scored food: 0 plant, 1 meat, 0 bamboo",
                    )
                ),
                encoding="utf-8",
            )
            (log_directory / "gamelog_2.log").write_text(
                "\n".join(
                    (
                        "Minimodules: elephant_graveyard",
                        "Elephant Graveyard: 0 meat",
                        "Elephant Graveyard after feeding: 0 meat",
                    )
                ),
                encoding="utf-8",
            )
            (log_directory / "gamelog_3.log").write_text(
                "\n".join(
                    (
                        "Minimodules: Spring",
                        "Spring eggs at setup: Rani=0, Radwin=0",
                        "ROUND 1 - FEEDING",
                        "Watering hole before feeding: 0 plant, 0 bamboo; "
                        "Spring eggs: Rani=1, Radwin=1",
                        "  Rani turn: S1 ate 1 egg food (Spring); "
                        "S2 ate 1 egg food (Spring)",
                        "  Radwin turn: discarded Card (+1 plant; Nature); "
                        "S2 gained 1 population (discarded a Spring egg); "
                        "discarded Card (+1 meat; Nature); "
                        "S2 ate 1 egg food (Spring)",
                        "Watering hole after feeding: 0 plant, 0 bamboo; "
                        "Spring eggs: Rani=0, Radwin=0",
                    )
                ),
                encoding="utf-8",
            )

            report_path = run_analysis(
                log_directory,
                Path(temporary_directory) / "analysis",
                ["module_data"],
            )[0]
            workbook = load_workbook(report_path, data_only=True)
            rows = list(workbook.active.iter_rows(min_row=2, values_only=True))
            workbook.close()

        self.assertEqual(
            rows,
            [
                ("metric", "total", "average_per_game", "games"),
                ("Meat added in the graveyard", 3, 1.5, 2),
                ("Meat eaten from the graveyard", 2, 1, 2),
                ("Eggs added to the WH", 2, 2, 1),
                ("Eggs discarded", 1, 1, 1),
                ("Opponent eggs eaten", 1, 1, 1),
                ("Own eggs eaten", 2, 2, 1),
            ],
        )

    def test_module_data_omits_graveyard_metrics_when_it_is_not_enabled(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_directory = Path(temporary_directory)
            (log_directory / "gamelog_1.log").write_text(
                "\n".join(
                    (
                        "Minimodules: Spring",
                        "ROUND 1 - FEEDING",
                        "Watering hole before feeding: 0 plant, 0 bamboo; "
                        "Spring eggs: Rani=0, Radwin=0",
                        "Watering hole after feeding: 0 plant, 0 bamboo; "
                        "Spring eggs: Rani=0, Radwin=0",
                    )
                ),
                encoding="utf-8",
            )

            stats = ModuleDataParser().parse_folder(log_directory)

        self.assertNotIn("Meat added in the graveyard", stats)
        self.assertNotIn("Meat eaten from the graveyard", stats)
        self.assertEqual(
            {metric: value.total for metric, value in stats.items()},
            {
                "Eggs added to the WH": 0,
                "Eggs discarded": 0,
                "Opponent eggs eaten": 0,
                "Own eggs eaten": 0,
            },
        )

    def test_module_data_parser_reads_a_real_elephant_graveyard_game_log(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_1.log"
            GameLogger().run_game(
                GameEngine(
                    seed=1,
                    difficulty=Difficulty.EASY,
                    minimodules=["Elephant Graveyard"],
                ),
                log_path,
                game_number=1,
            )

            stats = ModuleDataParser().parse_folder(temporary_directory)

        self.assertEqual(
            {metric: value.games for metric, value in stats.items()},
            {
                "Meat added in the graveyard": 1,
                "Meat eaten from the graveyard": 1,
            },
        )
        self.assertGreaterEqual(
            stats["Meat added in the graveyard"].total,
            stats["Meat eaten from the graveyard"].total,
        )

    def test_module_data_parser_reads_a_real_spring_game_log(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_1.log"
            GameLogger().run_game(
                GameEngine(
                    seed=1,
                    difficulty=Difficulty.EASY,
                    minimodules=["Spring"],
                ),
                log_path,
                game_number=1,
            )

            stats = ModuleDataParser().parse_folder(temporary_directory)

        self.assertEqual(
            {metric: value.games for metric, value in stats.items()},
            {
                "Eggs added to the WH": 1,
                "Eggs discarded": 1,
                "Opponent eggs eaten": 1,
                "Own eggs eaten": 1,
            },
        )

    def test_module_data_report_counts_bamboo_and_other_food_discarded_at_scoring(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_directory = Path(temporary_directory) / "simulations"
            log_directory.mkdir()
            (log_directory / "gamelog_bamboo.log").write_text(
                "\n".join(
                    (
                        "Modules: bamboo_grove",
                        "ROUND 1 - FEEDING",
                        "  Rani after feeding:",
                        "    S1 Monophagous (food (plant/meat/bamboo)=2/1/3); fed=6/2",
                        "    S2 Forager (food (plant/meat/bamboo)=1/2/4); fed=7/2",
                        "ROUND 1 - SCORING",
                        "    S1 bamboo food: 3 scored",
                        "    S1 scored food: 0 plant, 0 meat, 3 bamboo",
                        "    S2 bamboo food: 4 discarded",
                        "    S2 scored food: 1 plant, 2 meat, 0 bamboo",
                    )
                ),
                encoding="utf-8",
            )

            report_path = run_analysis(
                log_directory,
                Path(temporary_directory) / "analysis",
                ["module_data"],
            )[0]
            workbook = load_workbook(report_path, data_only=True)
            rows = list(workbook.active.iter_rows(min_row=2, values_only=True))
            workbook.close()

        self.assertEqual(
            rows,
            [
                ("metric", "total", "average_per_game", "games"),
                ("Bamboo eaten but discarded at scoring", 4, 4, 1),
                ("Other food eaten but discarded at scoring", 3, 3, 1),
            ],
        )

    def test_module_data_parser_reads_a_real_bamboo_grove_game_log(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_1.log"
            GameLogger().run_game(
                GameEngine(
                    seed=1,
                    difficulty=Difficulty.EASY,
                    modules=["bamboo_grove"],
                ),
                log_path,
                game_number=1,
            )

            stats = ModuleDataParser().parse_folder(temporary_directory)

        self.assertEqual(
            {metric: value.games for metric, value in stats.items()},
            {
                "Bamboo eaten but discarded at scoring": 1,
                "Other food eaten but discarded at scoring": 1,
            },
        )


if __name__ == "__main__":
    unittest.main()
