"""Tests for counting trait assignments in game logs."""

import tempfile
import unittest
from pathlib import Path

from openpyxl import load_workbook
from src.nature_solo_bot.analysis import TraitAssignmentParser
from src.nature_solo_bot.cli.analyze_traits import run_analysis


def _read_spreadsheet_rows(report_path):
    workbook = load_workbook(report_path, data_only=True)
    try:
        worksheet = workbook.active
        rows = []
        for row in worksheet.iter_rows(min_row=2):
            if all(cell.value is None for cell in row):
                continue
            values = []
            for cell in row:
                value = cell.value
                if value is None:
                    values.append("")
                elif isinstance(value, float):
                    number_format = cell.number_format
                    decimals = (
                        len(number_format.partition(".")[2].rstrip("%"))
                        if "." in number_format
                        else 0
                    )
                    formatted = f"{value * (100 if number_format.endswith('%') else 1):.{decimals}f}"
                    if "#" in number_format:
                        formatted = formatted.rstrip("0").rstrip(".")
                    if number_format.endswith("%"):
                        formatted += "%"
                    values.append(formatted)
                else:
                    values.append(str(value))
            rows.append(values)
        return rows
    finally:
        workbook.close()


class TraitAssignmentParserTest(unittest.TestCase):
    # SPRING
    def test_player_position_report_includes_scored_eggs_for_spring_games(self):
        log_lines = (
            "FULL GAME SETUP",
            "Minimodules: Spring",
            "Players: Rani, Radwin",
            "Rounds: 1",
            "First player: Rani",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani hand: empty",
            "  S1 Fox (tree=PINK, size=1, population=1, traits=[Fast])",
            "Radwin hand: empty",
            "  S2 Bear (tree=PINK, size=1, population=1, traits=[none])",
            "ROUND 1 - FEEDING",
            "  Rani turn: S1 ate 2 egg food (Spring)",
            "Watering hole after feeding: 0 plant, 0 bamboo; Spring eggs: Rani=0, Radwin=0",
            "  Rani after feeding:",
            "    S1 Fox (tree=PINK, size=1, population=1, traits=[Fast])",
            "  Radwin after feeding:",
            "    S2 Bear (tree=PINK, size=1, population=1, traits=[none])",
            "ROUND 1 - SCORING",
            "    S1 scored food: 0 plant, 0 meat, 0 bamboo, 2 egg",
            "    S2 scored food: 0 plant, 0 meat, 0 bamboo, 0 egg",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            logs = root / "logs"
            logs.mkdir()
            (logs / "gamelog_1_spring.log").write_text(
                "\n".join(log_lines),
                encoding="utf-8",
            )
            parser = TraitAssignmentParser()
            stats = parser.parse_winner_loser(logs)
            report_path = run_analysis(
                logs,
                root / "reports",
                ("player_positions",),
            )[0]
            report_rows = _read_spreadsheet_rows(report_path)

        self.assertTrue(parser.includes_spring)
        self.assertEqual(stats["winning_player"].eggs_eaten, 2)
        self.assertIn(["Eggs scored", "2", "0", "0"], report_rows)

    # ELEPHANT_GRAVEYARD
    def test_player_position_report_aggregates_game_and_species_stats(self):
        log_lines = (
            "FULL GAME SETUP",
            "Modules: bamboo_grove",
            "Minimodules: Elephant Graveyard",
            "Players: Rani, Radwin",
            "Rounds: 2",
            "First player: Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani hand: empty",
            "  S1 Fox (tree=PINK, size=1, population=3, traits=[Clawed, Clawed])",
            "Radwin hand: empty",
            "  S2 Bear (tree=PINK, size=1, population=2, traits=[Fast])",
            "ROUND 1 - FEEDING",
            "  Rani turn: S1 ate 1 meat food (Elephant Graveyard)",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "  Rani after feeding:",
            "    S1 Fox (tree=PINK, size=1, population=2, traits=[Clawed, Clawed])",
            "  Radwin after feeding:",
            "    S2 Bear (tree=PINK, size=1, population=2, traits=[Fast])",
            "ROUND 1 - SCORING",
            "    S1 scored food: 1 plant, 1 meat, 0 bamboo",
            "    S2 scored food: 0 plant, 1 meat, 1 bamboo",
            "ROUND 2 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani hand: empty",
            "  S1 Fox (tree=PINK, size=1, population=3, traits=[Clawed, Clawed])",
            "Radwin hand: empty",
            "  S2 Bear (tree=PINK, size=1, population=2, traits=[Fast, Fast])",
            "ROUND 2 - FEEDING",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "  Radwin after feeding:",
            "    S2 Bear (tree=PINK, size=1, population=1, traits=[Fast, Fast])",
            "ROUND 2 - SCORING",
            "    S2 scored food: 2 plant, 0 meat, 1 bamboo",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            logs = root / "logs"
            logs.mkdir()
            (logs / "gamelog_1_player_positions.log").write_text(
                "\n".join(log_lines),
                encoding="utf-8",
            )
            (logs / "gamelog_2_tied.log").write_text(
                "\n".join(line.replace("Winner: Rani", "Winner: None") for line in log_lines),
                encoding="utf-8",
            )

            parser = TraitAssignmentParser()
            stats = parser.parse_winner_loser(logs)
            report_path = run_analysis(
                logs,
                root / "reports",
                ("player_positions",),
            )[0]
            report_rows = _read_spreadsheet_rows(report_path)

        winner = stats["winning_player"]
        loser = stats["losing_player"]
        tied = stats["tied_player"]
        self.assertEqual((winner.first_player_count, winner.second_player_count), (0, 1))
        self.assertEqual((loser.first_player_count, loser.second_player_count), (1, 0))
        self.assertEqual((tied.first_player_count, tied.second_player_count), (1, 1))
        self.assertEqual((winner.total_food, winner.elephant_graveyard_food), (2, 1))
        self.assertEqual((loser.total_food, loser.bamboo_food), (5, 2))
        self.assertEqual((tied.total_food, tied.bamboo_food), (7, 2))
        self.assertEqual(winner.most_played_traits, [("Clawed", 4)])
        self.assertEqual(loser.most_played_traits, [("Fast", 3)])
        self.assertEqual(sum(player.total_species for player in stats.values()), 4)
        self.assertEqual((winner.total_population_given, loser.total_population_given), (4, 2))
        self.assertEqual((winner.total_population_lost, loser.total_population_lost), (4, 1))
        self.assertEqual((winner.extinct_species, winner.total_species), (1, 1))
        self.assertEqual((loser.extinct_species, loser.total_species), (0, 1))
        self.assertEqual(
            report_rows[0],
            ["metric", "winning_player", "losing_player", "tied_player"],
        )
        self.assertEqual(report_rows[1], ["First player", "0", "1", "1"])
        self.assertEqual(report_rows[2], ["Second player", "1", "0", "1"])
        self.assertIn(
            ["Food scored from Elephant Graveyard", "1", "0", "1"],
            report_rows,
        )
        self.assertIn(["Bamboo scored", "0", "2", "2"], report_rows)

    def test_counts_assignments_by_winner_and_loser_recursively(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            folder = Path(temporary_directory)
            nested_folder = folder / "difficulty"
            nested_folder.mkdir()
            (folder / "gamelog_2_first.log").write_text(
                "\n".join(
                    (
                        "FULL GAME SETUP",
                        "Players: Rani, Radwin",
                        "ROUND 1 - ADAPTATION",
                        "  Rani: Card -> S1 trait 'Fast'",
                        "  Rani: Card -> S1 trait 'Fast'",
                        "  Radwin: Card -> S2 trait 'Clawed'",
                        "Winner: Rani",
                    )
                ),
                encoding="utf-8",
            )
            (nested_folder / "gamelog_2_second.log").write_text(
                "\n".join(
                    (
                        "Players: Rani, Radwin",
                        "  Rani: Card -> S1 trait 'Clawed'",
                        "  Radwin: Card -> S2 trait 'Fast'",
                        "Winner: Radwin",
                    )
                ),
                encoding="utf-8",
            )

            counts = TraitAssignmentParser().parse_folder(folder)

        self.assertEqual(counts["Fast"].winner, 3)
        self.assertEqual(counts["Fast"].loser, 0)
        self.assertEqual(counts["Clawed"].winner, 0)
        self.assertEqual(counts["Clawed"].loser, 2)

    def test_counts_assignments_in_a_tied_game_separately(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_tied.log"
            log_path.write_text(
                "\n".join(
                    (
                        "Players: Rani, Radwin",
                        "  Rani: Card -> S1 trait 'Fast'",
                        "  Radwin: Card -> S2 trait 'Clawed'",
                        "Winner: None",
                    )
                ),
                encoding="utf-8",
            )

            counts = TraitAssignmentParser().parse_folder(temporary_directory)

        self.assertEqual(counts["Fast"].winner, 0)
        self.assertEqual(counts["Fast"].loser, 0)
        self.assertEqual(counts["Fast"].tied, 1)
        self.assertEqual(counts["Clawed"].tied, 1)

    def test_counts_solo_species_traits_from_first_preparation_only(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - PREPARATION",
            "Rani hand: empty",
            "  S1 Chomps (tree=PINK, size=1, population=1, "
            "traits=[Root Eating, Root Eating, Social])",
            "Radwin hand: empty",
            "  S2 Trim (tree=PINK, size=1, population=1, "
            "traits=[Stalking, Arboreal])",
            "ROUND 1 - ADAPTATION",
            "  Rani: Card -> S1 trait 'Fast'",
            "ROUND 2 - PREPARATION",
            "Rani hand: empty",
            "  S1 Chomps (tree=PINK, size=1, population=1, "
            "traits=[Root Eating, Root Eating, Social, Fast])",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_bamboo.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            counts = TraitAssignmentParser().parse_folder(temporary_directory)

        self.assertEqual(counts["Root Eating"].winner, 2)
        self.assertEqual(counts["Social"].winner, 1)
        self.assertEqual(counts["Stalking"].loser, 1)
        self.assertEqual(counts["Arboreal"].loser, 1)
        self.assertEqual(counts["Fast"].winner, 1)

    def test_fails_for_log_without_a_valid_winner(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_invalid.log"
            log_path.write_text(
                "Players: Rani, Radwin\nWinner: Nobody\n",
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "Winner"):
                TraitAssignmentParser().parse_folder(temporary_directory)

    def test_fails_when_folder_has_no_logs(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with self.assertRaisesRegex(ValueError, "No game log files"):
                TraitAssignmentParser().parse_folder(temporary_directory)

    def test_counts_trait_species_and_average_food_for_each_round(self):
        log_lines = (
            "FULL GAME SETUP",
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 SpeciesA (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Fast, Fast, Social], plant food=0, meat food=0)",
            "  S2 SpeciesB (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast], plant food=0, meat food=0)",
            "ROUND 1 - FEEDING",
            "  S1 ate 2 plant food",
            "  S1 ate 1 meat food by hunting",
            "Watering hole after feeding: 0",
            "ROUND 1 - SCORING",
            "ROUND 2 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 SpeciesA (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Social], plant food=0, meat food=0)",
            "  S2 SpeciesB (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Social], plant food=0, meat food=0)",
            "ROUND 2 - FEEDING",
            "  S1 ate 2 plant food",
            "Watering hole after feeding: 0",
            "ROUND 2 - SCORING",
            "GAME COMPLETE",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_test.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_food_by_trait(temporary_directory)

        self.assertEqual(stats["Fast"][1].species_count, 2)
        self.assertEqual(stats["Fast"][1].total_food, 3)
        self.assertEqual(stats["Fast"][1].average_food, 1.5)
        self.assertEqual(stats["Social"][1].species_count, 1)
        self.assertEqual(stats["Social"][1].total_food, 3)
        self.assertEqual(stats["Social"][2].species_count, 2)
        self.assertEqual(stats["Social"][2].total_food, 2)
        self.assertEqual(stats["Social"][2].average_food, 1)
        self.assertEqual(stats["Fast"][2].species_count, 0)
        self.assertEqual(stats["Fast"][2].total_food, 0)
        self.assertEqual(stats["Fast"][2].average_food, 0)

    def test_aggregates_exact_trait_combinations_and_population_outcomes(self):
        log_lines = (
            "FULL GAME SETUP",
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 SpeciesA (tree=PINK, size=1, attack=1, defense=1, "
            "population=4, traits=[Social, Fast, Social], plant food=0, meat food=0)",
            "  S2 SpeciesB (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast, Social, Social], plant food=0, meat food=0)",
            "  S3 SpeciesC (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast], plant food=0, meat food=0)",
            "  S4 SpeciesD (tree=PINK, size=1, attack=1, defense=1, "
            "population=1, traits=[none], plant food=0, meat food=0)",
            "ROUND 1 - FEEDING",
            "  S1 ate 2 plant food",
            "  S1 ate 1 meat food by hunting",
            "  S2 ate 1 plant food",
            "  S3 ate 2 plant food",
            "Watering hole after feeding: 0",
            "  Rani species after feeding:",
            "    S1 SpeciesA (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Fast, Social, Social], plant food=0, meat food=0); fed=3/3",
            "    S3 SpeciesC (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast], plant food=0, meat food=0); fed=2/2",
            "ROUND 1 - SCORING",
            "GAME COMPLETE",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_test.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(temporary_directory)

        duplicate_combo = ("Fast", "Social", "Social")
        self.assertEqual(stats[duplicate_combo].species_rounds_present, 2)
        self.assertEqual(stats[duplicate_combo].times_extinct, 1)
        self.assertEqual(stats[duplicate_combo].total_food, 4)
        self.assertEqual(stats[duplicate_combo].average_food_per_round, 2)
        self.assertEqual(stats[duplicate_combo].total_population_at_start_of_feeding, 6)
        self.assertEqual(stats[duplicate_combo].total_lost_population, 3)
        self.assertEqual(stats[("Fast",)].species_rounds_present, 1)
        self.assertEqual(stats[("Fast",)].total_lost_population, 0)
        self.assertEqual(stats[()].species_rounds_present, 1)
        self.assertEqual(stats[()].times_extinct, 1)
        self.assertEqual(stats[()].total_food, 0)
        self.assertEqual(stats[()].total_population_at_start_of_feeding, 1)
        self.assertEqual(stats[()].total_lost_population, 1)

    def test_separates_starved_and_hunted_population_losses(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "  S2 Glutton (tree=PINK, size=1, population=2, traits=[Fast])",
            "ROUND 1 - FEEDING",
            "  Rani turn: S1 ate 1 meat food (hunt; S2 -1 pop); "
            "S1 starved (3 -> 2)",
            "Watering hole after feeding: 0",
            "  Rani species after feeding:",
            "    S1 Evader (tree=PINK, size=1, population=2, traits=[Fast])",
            "ROUND 1 - SCORING",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_losses.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(temporary_directory)

        fast = stats[("Fast",)]
        self.assertEqual(fast.starved_population, 1)
        self.assertEqual(fast.hunted_population, 1)

    def test_aggregates_food_extinctions_and_population_by_solo_species(self):
        log_lines = (
            "FULL GAME SETUP",
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=4, traits=[Fast], plant food=0, meat food=0)",
            "  S2 Glutton (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[none], plant food=0, meat food=0)",
            "  S3 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Social], plant food=0, meat food=0)",
            "ROUND 1 - FEEDING",
            "  S1 ate 2 plant food",
            "  S3 ate 1 meat food by hunting",
            "Watering hole after feeding: 0",
            "  Rani species after feeding:",
            "    S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Fast], plant food=2, meat food=0); fed=2/3",
            "ROUND 1 - SCORING",
            "ROUND 2 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Fast], plant food=0, meat food=0)",
            "ROUND 2 - FEEDING",
            "Watering hole after feeding: 0",
            "  Rani species after feeding:",
            "    S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=3, traits=[Fast], plant food=0, meat food=0); fed=0/3",
            "ROUND 2 - SCORING",
            "GAME COMPLETE",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_test.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_solo_species(temporary_directory)

        self.assertEqual(stats["Evader"].species_rounds_present, 3)
        self.assertEqual(stats["Evader"].times_extinct, 1)
        self.assertEqual(stats["Evader"].total_food, 3)
        self.assertEqual(stats["Evader"].average_food_per_round, 1)
        self.assertEqual(stats["Evader"].total_population_at_start_of_feeding, 9)
        self.assertEqual(stats["Evader"].total_lost_population, 3)
        self.assertEqual(stats["Glutton"].species_rounds_present, 1)
        self.assertEqual(stats["Glutton"].times_extinct, 1)
        self.assertEqual(stats["Glutton"].total_lost_population, 3)

    def test_parses_compact_logger_format(self):
        log_lines = (
            "FULL GAME SETUP",
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "  Rani: Fast -> S1 trait 'Fast'",
            "Species at the end of adaptation:",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "  S2 Glutton (tree=PINK, size=1, population=2, traits=[none])",
            "ROUND 1 - FEEDING",
            "Watering hole after feeding: 0",
            "  Rani turn: S1 ate 2 plant food; S1 ate 1 bamboo food",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "  Radwin: S2 Glutton ate 1 food (0 plant, 1 meat); population 2 to extinct",
            "ROUND 1 - SCORING",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_compact.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")
            parser = TraitAssignmentParser()

            assignments = parser.parse_folder(temporary_directory)
            food_by_trait = parser.parse_food_by_trait(temporary_directory)
            combinations = parser.parse_trait_combinations(temporary_directory)
            solo_species = parser.parse_solo_species(temporary_directory)

        self.assertEqual(assignments["Fast"].winner, 1)
        self.assertEqual(food_by_trait["Fast"][1].total_food, 3)
        self.assertEqual(combinations[("Fast",)].total_food, 3)
        self.assertEqual(combinations[("Fast",)].total_bamboo_food, 1)
        self.assertEqual(combinations[("Fast",)].total_lost_population, 0)
        self.assertEqual(combinations[()].times_extinct, 1)
        self.assertEqual(combinations[()].total_food, 1)
        self.assertEqual(combinations[()].total_meat_food, 1)
        self.assertEqual(solo_species["Evader"].total_food, 3)
        self.assertEqual(solo_species["Evader"].total_bamboo_food, 1)
        self.assertEqual(solo_species["Glutton"].times_extinct, 1)
        self.assertEqual(solo_species["Glutton"].total_lost_population, 2)

    def test_parses_bamboo_food_from_compact_feeding_summaries(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "ROUND 1 - FEEDING",
            "Watering hole after feeding: 0 plant, 2 bamboo",
            "  Rani: S1 Evader ate 3 food (1 plant, 0 meat, 2 bamboo); "
            "population 3 to 2",
            "ROUND 1 - SCORING",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_bamboo.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")
            parser = TraitAssignmentParser()

            food_by_trait = parser.parse_food_by_trait(temporary_directory)
            combinations = parser.parse_trait_combinations(temporary_directory)
            solo_species = parser.parse_solo_species(temporary_directory)

        self.assertEqual(food_by_trait["Fast"][1].total_food, 3)
        self.assertEqual(food_by_trait["Fast"][1].total_plant_food, 1)
        self.assertEqual(food_by_trait["Fast"][1].total_meat_food, 0)
        self.assertEqual(food_by_trait["Fast"][1].total_bamboo_food, 2)
        self.assertEqual(combinations[("Fast",)].total_bamboo_food, 2)
        self.assertEqual(solo_species["Evader"].total_bamboo_food, 2)

    def test_excludes_bamboo_discarded_at_scoring(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "  S2 Glutton (tree=PINK, size=1, population=2, traits=[none])",
            "ROUND 1 - FEEDING",
            "  Rani: S1 Evader ate 3 food (1 plant, 0 meat, 2 bamboo); "
            "population 3 to 2",
            "  Radwin: S2 Glutton ate 2 food (2 plant, 0 meat, 0 bamboo); "
            "population 2 to extinct",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "ROUND 1 - SCORING",
            "    S1 bamboo food: 2 discarded",
            "    S1 scored food: 1 plant, 0 meat, 0 bamboo",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_discarded.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(temporary_directory)

        self.assertEqual(stats[("Fast",)].total_food, 1)
        self.assertEqual(stats[("Fast",)].total_plant_food, 1)
        self.assertEqual(stats[("Fast",)].total_bamboo_food, 0)
        self.assertEqual(stats[()].total_food, 0)

    def test_counts_stored_bamboo_when_it_is_scored_at_game_end(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "ROUND 1 - FEEDING",
            "  Rani: S1 Evader ate 2 food (0 plant, 0 meat, 2 bamboo); "
            "population 3 to 2",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "ROUND 1 - SCORING",
            "    S1 bamboo food: 2 stored",
            "ROUND 2 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Fast])",
            "ROUND 2 - FEEDING",
            "  Rani: S1 Evader ate 1 food (0 plant, 0 meat, 1 bamboo); "
            "population 3 to 2",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "ROUND 2 - SCORING",
            "    S1 bamboo food: 1 scored",
            "    S1 stored bamboo food: 2 scored",
            "    S1 scored food: 0 plant, 0 meat, 3 bamboo",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_stored.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(temporary_directory)
            by_trait = TraitAssignmentParser().parse_food_by_trait(temporary_directory)

        self.assertEqual(stats[("Fast",)].total_bamboo_food, 3)
        self.assertEqual(stats[("Fast",)].total_food, 3)
        self.assertEqual(by_trait["Fast"][1].total_bamboo_food, 0)
        self.assertEqual(by_trait["Fast"][2].total_bamboo_food, 3)

    def test_monophagous_fallback_excludes_unscored_spring_eggs(self):
        log_lines = (
            "FULL GAME SETUP",
            "Modules: bamboo_grove",
            "Minimodules: Spring",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Monophagous])",
            "ROUND 1 - FEEDING",
            "  Rani: S1 Evader ate 4 food (1 plant, 1 meat, 1 bamboo, 1 egg); "
            "population 3 to 2",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "ROUND 1 - SCORING",
            "    S1 bamboo food: 1 scored",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_1_monophagous.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(
                temporary_directory
            )[("Monophagous",)]

        self.assertEqual(stats.total_food, 1)
        self.assertEqual(stats.total_bamboo_food, 1)
        self.assertEqual(stats.eggs_eaten, 0)

    def test_elephant_graveyard_food_is_capped_by_scored_meat(self):
        food = TraitAssignmentParser._read_food_totals(
            ["  Rani turn: S1 ate 2 meat food (Elephant Graveyard)"],
            ["    S1 scored food: 0 plant, 1 meat, 0 bamboo"],
        )["S1"]

        self.assertEqual(food.total, 1)
        self.assertEqual(food.meat, 1)
        self.assertEqual(food.elephant_graveyard, 1)

    def test_trait_performance_uses_round_one_exposure_and_all_feeding_rounds(self):
        games = (
            (
                "first",
                (
                    "Players: Rani, Radwin",
                    "Rounds: 1",
                    "First player: Rani",
                    "ROUND 1 - ADAPTATION",
                    "Species at the end of adaptation:",
                    "Rani hand: empty",
                    "  S1 Fox (tree=PINK, size=1, population=3, "
                    "traits=[Fast, Fast, Social])",
                    "Radwin hand: empty",
                    "  S2 Bear (tree=PINK, size=1, population=2, traits=[Clawed])",
                    "ROUND 1 - FEEDING",
                    "  Rani turn: S1 ate 2 plant food",
                    "  Radwin turn: S2 ate 1 plant food",
                    "Watering hole after feeding: 0 plant",
                    "  Rani after feeding:",
                    "    S1 Fox (tree=PINK, size=1, population=2, "
                    "traits=[Fast, Fast, Social])",
                    "  Radwin after feeding:",
                    "    S2 Bear (tree=PINK, size=1, population=1, traits=[Clawed])",
                    "ROUND 1 - SCORING",
                    "    S1 scored food: 2 plant, 0 meat, 0 bamboo",
                    "    S2 scored food: 1 plant, 0 meat, 0 bamboo",
                    "Completed rounds: 1; final scores: Rani=10, Radwin=8",
                    "Winner: Rani",
                ),
            ),
            (
                "second",
                (
                    "Players: Rani, Radwin",
                    "Rounds: 1",
                    "First player: Radwin",
                    "ROUND 1 - ADAPTATION",
                    "Species at the end of adaptation:",
                    "Rani hand: empty",
                    "  S1 Fox (tree=PINK, size=1, population=1, traits=[Fast])",
                    "Radwin hand: empty",
                    "  S2 Bear (tree=PINK, size=1, population=1, traits=[Clawed])",
                    "ROUND 1 - FEEDING",
                    "  Rani turn: S1 ate 0 plant food",
                    "  Radwin turn: S2 ate 1 plant food",
                    "Watering hole after feeding: 0 plant",
                    "  Rani: S1 Fox ate 0 food (0 plant, 0 meat, 0 bamboo); "
                    "population 1 to extinct",
                    "  Radwin after feeding:",
                    "    S2 Bear (tree=PINK, size=1, population=1, traits=[Clawed])",
                    "ROUND 1 - SCORING",
                    "    S1 scored food: 0 plant, 0 meat, 0 bamboo",
                    "    S2 scored food: 1 plant, 0 meat, 0 bamboo",
                    "Completed rounds: 1; final scores: Rani=3, Radwin=5",
                    "Winner: Radwin",
                ),
            ),
            (
                "tied",
                (
                    "Players: Rani, Radwin",
                    "Rounds: 1",
                    "First player: Rani",
                    "ROUND 1 - ADAPTATION",
                    "Species at the end of adaptation:",
                    "Rani hand: empty",
                    "  S1 Fox (tree=PINK, size=1, population=1, traits=[Tusked])",
                    "Radwin hand: empty",
                    "  S2 Bear (tree=PINK, size=1, population=1, traits=[Clawed])",
                    "ROUND 1 - FEEDING",
                    "Watering hole after feeding: 0 plant",
                    "  Rani after feeding:",
                    "    S1 Fox (tree=PINK, size=1, population=1, traits=[Tusked])",
                    "  Radwin after feeding:",
                    "    S2 Bear (tree=PINK, size=1, population=1, traits=[Clawed])",
                    "ROUND 1 - SCORING",
                    "    S1 scored food: 0 plant, 0 meat, 0 bamboo",
                    "    S2 scored food: 0 plant, 0 meat, 0 bamboo",
                    "Completed rounds: 1; final scores: Rani=4, Radwin=4",
                    "Winner: None",
                ),
            ),
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            logs = root / "logs"
            logs.mkdir()
            for name, log_lines in games:
                (logs / f"gamelog_{name}.log").write_text(
                    "\n".join(log_lines),
                    encoding="utf-8",
                )

            stats = TraitAssignmentParser().parse_trait_performance(logs)
            report_path = run_analysis(
                logs,
                root / "reports",
                ("trait_performance",),
            )[0]
            rows = _read_spreadsheet_rows(report_path)
            report_rows = [dict(zip(rows[0], row)) for row in rows[1:]]

        fast = stats[("trait", ("Fast",))]
        self.assertEqual((fast.exposed_player_games, fast.wins, fast.losses), (2, 1, 1))
        self.assertEqual(fast.win_rate, 0.5)
        self.assertEqual(fast.average_score_margin, 0)
        self.assertEqual((fast.species_rounds_present, fast.times_extinct), (2, 1))
        self.assertEqual(fast.extinction_rate, 0.5)
        self.assertEqual(fast.food_per_starting_population, 0.5)
        combo = stats[("combination", ("Fast", "Fast", "Social"))]
        self.assertEqual((combo.exposed_player_games, combo.wins), (1, 1))
        tied_trait = stats[("trait", ("Tusked",))]
        self.assertEqual((tied_trait.exposed_player_games, tied_trait.ties), (1, 1))
        self.assertIsNone(tied_trait.win_rate)
        self.assertEqual(len(report_rows), len(stats))
        fast_row = next(
            row
            for row in report_rows
            if row["category"] == "trait" and row["trait_or_combination"] == "Fast"
        )
        self.assertEqual(fast_row["win_rate_decisive_games"], "50%")
        self.assertEqual(fast_row["food_per_starting_population"], "0.5")
        tied_row = next(
            row
            for row in report_rows
            if row["category"] == "trait" and row["trait_or_combination"] == "Tusked"
        )
        self.assertEqual(tied_row["win_rate_decisive_games"], "")

    def test_excludes_monophagous_food_types_without_exact_scored_food_line(self):
        log_lines = (
            "Players: Rani, Radwin",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, population=3, traits=[Monophagous])",
            "ROUND 1 - FEEDING",
            "  Rani: S1 Evader ate 4 food (2 plant, 1 meat, 1 bamboo); "
            "population 3 to 2",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "ROUND 1 - SCORING",
            "    S1 bamboo food: 1 scored",
            "Winner: Rani",
        )
        with tempfile.TemporaryDirectory() as temporary_directory:
            log_path = Path(temporary_directory) / "gamelog_2_monophagous.log"
            log_path.write_text("\n".join(log_lines), encoding="utf-8")

            stats = TraitAssignmentParser().parse_trait_combinations(temporary_directory)

        self.assertEqual(stats[("Monophagous",)].total_food, 1)
        self.assertEqual(stats[("Monophagous",)].total_plant_food, 0)
        self.assertEqual(stats[("Monophagous",)].total_meat_food, 0)
        self.assertEqual(stats[("Monophagous",)].total_bamboo_food, 1)

    # ELEPHANT_GRAVEYARD
    def test_food_reports_include_eg_column_and_totals_only_for_eg_games(self):
        log_lines = (
            "FULL GAME SETUP",
            "Minimodules: Elephant Graveyard",
            "ROUND 1 - ADAPTATION",
            "Species at the end of adaptation:",
            "Rani: hand=[]",
            "  S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast], food (plant/meat/bamboo)=0/0/0)",
            "ROUND 1 - FEEDING",
            "  Rani turn: S1 ate 1 meat food (Elephant Graveyard)",
            "Watering hole after feeding: 0 plant, 0 bamboo",
            "  Rani after feeding:",
            "    S1 Evader (tree=PINK, size=1, attack=1, defense=1, "
            "population=2, traits=[Fast], food (plant/meat/bamboo)=0/1/0); fed=1/2",
            "ROUND 1 - SCORING",
            "    S1 scored food: 0 plant, 1 meat, 0 bamboo",
        )
        analyses = ("food_by_trait", "trait_combinations", "solo_species")
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            eg_logs = root / "eg_logs"
            eg_logs.mkdir()
            (eg_logs / "gamelog_1_eg.log").write_text(
                "\n".join(log_lines),
                encoding="utf-8",
            )
            eg_reports = run_analysis(eg_logs, root / "eg_reports", analyses)

            core_logs = root / "core_logs"
            core_logs.mkdir()
            core_lines = tuple(
                line.replace(
                    "S1 ate 1 meat food (Elephant Graveyard)",
                    "S1 ate 1 meat food",
                )
                for line in log_lines
                if not line.startswith("Minimodules:")
            )
            (core_logs / "gamelog_1_core.log").write_text(
                "\n".join(core_lines),
                encoding="utf-8",
            )
            core_reports = run_analysis(core_logs, root / "core_reports", analyses)

            bamboo_logs = root / "bamboo_logs"
            bamboo_logs.mkdir()
            (bamboo_logs / "gamelog_1_bamboo.log").write_text(
                "\n".join(("Modules: bamboo_grove", *core_lines)),
                encoding="utf-8",
            )
            bamboo_reports = run_analysis(
                bamboo_logs,
                root / "bamboo_reports",
                analyses,
            )

            spring_lines = tuple(
                line.replace(
                    "Minimodules: Elephant Graveyard",
                    "Minimodules: Spring",
                )
                .replace(
                    "S1 ate 1 meat food (Elephant Graveyard)",
                    "S1 gained 1 population (discarded a Spring egg); "
                    "S1 ate 2 egg food (Spring)",
                )
                .replace(
                    "food (plant/meat/bamboo)=0/0/0",
                    "food (plant/meat/bamboo/egg)=0/0/0/2",
                )
                .replace(
                    "food (plant/meat/bamboo)=0/1/0",
                    "food (plant/meat/bamboo/egg)=0/0/0/2",
                )
                .replace(
                    "0 plant, 1 meat, 0 bamboo",
                    "0 plant, 0 meat, 0 bamboo, 2 egg",
                )
                for line in log_lines
            )
            spring_logs = root / "spring_logs"
            spring_logs.mkdir()
            (spring_logs / "gamelog_1_spring.log").write_text(
                "\n".join(spring_lines),
                encoding="utf-8",
            )
            spring_reports = run_analysis(
                spring_logs,
                root / "spring_reports",
                analyses,
            )

            eg_rows = []
            for report in eg_reports:
                eg_rows.append(_read_spreadsheet_rows(report))
            core_headers = []
            for report in core_reports:
                core_headers.append(_read_spreadsheet_rows(report)[0])
            bamboo_headers = []
            for report in bamboo_reports:
                bamboo_headers.append(_read_spreadsheet_rows(report)[0])
            spring_reports_rows = []
            for report in spring_reports:
                spring_reports_rows.append(_read_spreadsheet_rows(report))

            combination_workbook = next(
                report for report in eg_reports if report.name == "trait_combinations.xlsx"
            )
            workbook = load_workbook(combination_workbook, read_only=True)
            self.assertEqual(
                set(workbook.sheetnames),
                {
                    "Trait Combinations",
                    "Drop One Comparisons",
                    "Removed Trait Averages",
                    "Pair Averages",
                },
            )
            workbook.close()
        for rows in eg_rows:
            self.assertEqual(rows[0][-1], "food_scored_from_eg")
            self.assertNotIn("bamboo_food", rows[0])
            self.assertEqual(rows[1][-1], "1")
        self.assertTrue(
            all(
                "food_scored_from_eg" not in header
                and "bamboo_food" not in header
                for header in core_headers
            )
        )
        self.assertTrue(
            all("bamboo_food" in header for header in bamboo_headers)
        )
        for rows in spring_reports_rows:
            egg_column = rows[0].index("eggs_scored")
            self.assertEqual(rows[1][egg_column], "2")
        self.assertTrue(all("eggs_scored" not in header for header in core_headers))
        self.assertTrue(all("eggs_scored" not in header for header in bamboo_headers))


if __name__ == "__main__":
    unittest.main()
