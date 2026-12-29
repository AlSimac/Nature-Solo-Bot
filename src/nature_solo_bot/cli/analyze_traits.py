"""Command-line entry point for summarizing trait assignments in game logs."""

import argparse
import csv
import io
import tempfile
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TypeAlias

from ..analysis import (
    ModuleDataParser,
    ModuleDataStats,
    PlayerOutcomeStats,
    SoloSpeciesStats,
    TraitAssignmentCounts,
    TraitAssignmentParser,
    TraitCombinationStats,
    TraitPerformanceStats,
    TraitRoundFoodStats,
)
from ..analysis.spreadsheet_export import (
    analysis_report_title,
    export_csv_reports_as_spreadsheet,
)
from ..analysis.trait_combination_comparison import (
    write_trait_combination_comparison,
)

AnalysisCounts: TypeAlias = (
    dict[str, TraitAssignmentCounts]
    | dict[str, dict[int, TraitRoundFoodStats]]
    | dict[tuple[str, ...], TraitCombinationStats]
    | dict[tuple[str, tuple[str, ...]], TraitPerformanceStats]
    | dict[str, SoloSpeciesStats]
    | dict[str, PlayerOutcomeStats]
    | dict[str, ModuleDataStats]
)

_ANALYSES = {
    "trait_assignments": (None, "trait_assignment_counts.xlsx"),
    "food_by_trait": ("food_by_trait", "trait_food_by_round.xlsx"),
    "trait_combinations": ("trait_combinations", "trait_combinations.xlsx"),
    "solo_species": ("solo_species", "solo_species_stats.xlsx"),
    "trait_performance": ("trait_performance", "trait_performance.xlsx"),
    "player_positions": ("player_positions", "player_position_stats.xlsx"),
    "module_data": ("module_data", "module_data.xlsx"),
}


def _write_assignment_csv(writer, counts: dict[str, TraitAssignmentCounts]) -> None:
    writer.writerow(("trait", "winner_assignments", "loser_assignments", "tied_assignments"))
    for trait, trait_counts in counts.items():
        writer.writerow(
            (
                trait,
                trait_counts.winner,
                trait_counts.loser,
                trait_counts.tied,
            )
        )


def _write_module_data_csv(writer, counts: dict[str, ModuleDataStats]) -> None:
    writer.writerow(("metric", "total", "average_per_game", "games"))
    for metric, stats in counts.items():
        writer.writerow((metric, stats.total, f"{stats.average_per_game:.2f}", stats.games))


# ELEPHANT_GRAVEYARD
def _write_food_csv(
    writer,
    counts: dict[str, dict[int, TraitRoundFoodStats]],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = [
        "trait",
        "round",
        "species_count",
        "total_food",
        "plant_food",
        "meat_food",
    ]
    if includes_bamboo_grove:
        header.append("bamboo_food")
    # SPRING
    if includes_spring:
        header.append("eggs_scored")
    header.append("average_food")
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header.append("food_scored_from_eg")
    writer.writerow(header)
    for trait, rounds in counts.items():
        for round_number, stats in rounds.items():
            row = [
                trait,
                round_number,
                stats.species_count,
                stats.total_food,
                stats.total_plant_food,
                stats.total_meat_food,
            ]
            if includes_bamboo_grove:
                row.append(stats.total_bamboo_food)
            # SPRING
            if includes_spring:
                row.append(stats.eggs_eaten)
            row.append(f"{stats.average_food:.2f}")
            # ELEPHANT_GRAVEYARD
            if includes_elephant_graveyard:
                row.append(stats.total_elephant_graveyard_food)
            writer.writerow(row)


# ELEPHANT_GRAVEYARD
def _write_combination_csv(
    writer,
    counts: dict[tuple[str, ...], TraitCombinationStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = [
        "trait_combination",
        "species_rounds_present",
        "times_extinct",
        "extinction_rate",
        "total_food",
        "plant_food",
        "meat_food",
    ]
    if includes_bamboo_grove:
        header.append("bamboo_food")
    # SPRING
    if includes_spring:
        header.append("eggs_scored")
    header.extend(
        (
            "average_food_per_species_round",
            "total_population_at_start_of_feeding",
            "total_lost_population",
            "starved_population",
            "hunted_population",
            "average_lost_population",
        )
    )
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header.append("food_scored_from_eg")
    writer.writerow(header)
    for combination, stats in counts.items():
        combination_name = "No traits" if not combination else " + ".join(combination)
        row = [
            combination_name,
            stats.species_rounds_present,
            stats.times_extinct,
            f"{stats.extinction_rate:.2%}",
            stats.total_food,
            stats.total_plant_food,
            stats.total_meat_food,
        ]
        if includes_bamboo_grove:
            row.append(stats.total_bamboo_food)
        # SPRING
        if includes_spring:
            row.append(stats.eggs_eaten)
        row.extend(
            (
                f"{stats.average_food_per_round:.2f}",
                stats.total_population_at_start_of_feeding,
                stats.total_lost_population,
                stats.starved_population,
                stats.hunted_population,
                f"{stats.average_lost_population:.2f}",
            )
        )
        # ELEPHANT_GRAVEYARD
        if includes_elephant_graveyard:
            row.append(stats.total_elephant_graveyard_food)
        writer.writerow(row)


# ELEPHANT_GRAVEYARD
def _write_solo_species_csv(
    writer,
    counts: dict[str, SoloSpeciesStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = [
        "solo_species",
        "species_rounds_present",
        "times_extinct",
        "extinction_rate",
        "total_food",
        "plant_food",
        "meat_food",
    ]
    if includes_bamboo_grove:
        header.append("bamboo_food")
    # SPRING
    if includes_spring:
        header.append("eggs_scored")
    header.extend(
        (
            "average_food_per_species_round",
            "total_population_at_start_of_feeding",
            "total_lost_population",
            "starved_population",
            "hunted_population",
            "average_lost_population",
        )
    )
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header.append("food_scored_from_eg")
    writer.writerow(header)
    for solo_species, stats in counts.items():
        row = [
            solo_species,
            stats.species_rounds_present,
            stats.times_extinct,
            f"{stats.extinction_rate:.2%}",
            stats.total_food,
            stats.total_plant_food,
            stats.total_meat_food,
        ]
        if includes_bamboo_grove:
            row.append(stats.total_bamboo_food)
        # SPRING
        if includes_spring:
            row.append(stats.eggs_eaten)
        row.extend(
            (
                f"{stats.average_food_per_round:.2f}",
                stats.total_population_at_start_of_feeding,
                stats.total_lost_population,
                stats.starved_population,
                stats.hunted_population,
                f"{stats.average_lost_population:.2f}",
            )
        )
        # ELEPHANT_GRAVEYARD
        if includes_elephant_graveyard:
            row.append(stats.total_elephant_graveyard_food)
        writer.writerow(row)


def _format_most_played_trait(stats: PlayerOutcomeStats) -> str:
    if not stats.most_played_traits:
        return "None"
    return "; ".join(
        f"{trait} ({count})" for trait, count in stats.most_played_traits
    )


def _write_trait_performance_csv(
    writer,
    counts: dict[tuple[str, tuple[str, ...]], TraitPerformanceStats],
) -> None:
    writer.writerow(
        (
            "category",
            "trait_or_combination",
            "exposed_player_games_round_1",
            "wins",
            "losses",
            "ties",
            "win_rate_decisive_games",
            "average_score_margin",
            "species_rounds_present",
            "extinctions",
            "extinction_rate",
            "total_food",
            "total_starting_population",
            "starved_population",
            "hunted_population",
            "food_per_starting_population",
        )
    )
    for (category, traits), stats in counts.items():
        name = "No traits" if not traits else " + ".join(traits)
        writer.writerow(
            (
                category,
                name,
                stats.exposed_player_games,
                stats.wins,
                stats.losses,
                stats.ties,
                "" if stats.win_rate is None else f"{stats.win_rate:.2%}",
                (
                    ""
                    if stats.average_score_margin is None
                    else f"{stats.average_score_margin:.2f}"
                ),
                stats.species_rounds_present,
                stats.times_extinct,
                f"{stats.extinction_rate:.2%}",
                stats.total_food,
                stats.total_population_at_start_of_feeding,
                stats.starved_population,
                stats.hunted_population,
                f"{stats.food_per_starting_population:.2f}",
            )
        )


# ELEPHANT_GRAVEYARD
def _write_player_position_csv(
    writer,
    counts: dict[str, PlayerOutcomeStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    winner = counts["winning_player"]
    loser = counts["losing_player"]
    tied = counts["tied_player"]
    rows = [
        (
            "First player",
            winner.first_player_count,
            loser.first_player_count,
            tied.first_player_count,
        ),
        (
            "Second player",
            winner.second_player_count,
            loser.second_player_count,
            tied.second_player_count,
        ),
        ("Total food scored", winner.total_food, loser.total_food, tied.total_food),
        ("Plant scored", winner.plant_food, loser.plant_food, tied.plant_food),
        ("Meat scored", winner.meat_food, loser.meat_food, tied.meat_food),
        (
            "Most played trait",
            _format_most_played_trait(winner),
            _format_most_played_trait(loser),
            _format_most_played_trait(tied),
        ),
        (
            "Total population given",
            winner.total_population_given,
            loser.total_population_given,
            tied.total_population_given,
        ),
        (
            "Total population lost",
            winner.total_population_lost,
            loser.total_population_lost,
            tied.total_population_lost,
        ),
        (
            "Starved population",
            winner.starved_population,
            loser.starved_population,
            tied.starved_population,
        ),
        (
            "Hunted population",
            winner.hunted_population,
            loser.hunted_population,
            tied.hunted_population,
        ),
        (
            "Extinction rate",
            f"{winner.extinct_species}/{winner.total_species} "
            f"({winner.extinction_rate:.2%})",
            f"{loser.extinct_species}/{loser.total_species} "
            f"({loser.extinction_rate:.2%})",
            f"{tied.extinct_species}/{tied.total_species} "
            f"({tied.extinction_rate:.2%})",
        ),
    ]
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        rows.append(
            (
                "Food scored from Elephant Graveyard",
                winner.elephant_graveyard_food,
                loser.elephant_graveyard_food,
                tied.elephant_graveyard_food,
            )
        )
    if includes_bamboo_grove:
        rows.append(
            ("Bamboo scored", winner.bamboo_food, loser.bamboo_food, tied.bamboo_food)
        )
    # SPRING
    if includes_spring:
        rows.append(
            ("Eggs scored", winner.eggs_eaten, loser.eggs_eaten, tied.eggs_eaten)
        )
    writer.writerow(("metric", "winning_player", "losing_player", "tied_player"))
    writer.writerows(rows)


# ELEPHANT_GRAVEYARD
def _print_player_position_counts(
    counts: dict[str, PlayerOutcomeStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    output = io.StringIO()
    _write_player_position_csv(
        csv.writer(output),
        counts,
        includes_bamboo_grove=includes_bamboo_grove,
        includes_elephant_graveyard=includes_elephant_graveyard,
        includes_spring=includes_spring,
    )
    for row in csv.reader(output.getvalue().splitlines()):
        print(" | ".join(row))


def _print_assignment_counts(counts: dict[str, TraitAssignmentCounts]) -> None:
    print("Trait | Winner assignments | Loser assignments | Tied-game assignments")
    for trait, trait_counts in counts.items():
        print(f"{trait} | {trait_counts.winner} | {trait_counts.loser} | " f"{trait_counts.tied}")


# ELEPHANT_GRAVEYARD
def _print_food_counts(
    counts: dict[str, dict[int, TraitRoundFoodStats]],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = "Trait | Round | Species with trait | Total food | Plant food | Meat food"
    if includes_bamboo_grove:
        header += " | Bamboo food"
    # SPRING
    if includes_spring:
        header += " | Eggs scored"
    header += " | Average food"
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header += " | Food scored from the EG"
    print(header)
    for trait, rounds in counts.items():
        for round_number, stats in rounds.items():
            row = (
                f"{trait} | {round_number} | {stats.species_count} | "
                f"{stats.total_food} | {stats.total_plant_food} | "
                f"{stats.total_meat_food}"
            )
            if includes_bamboo_grove:
                row += f" | {stats.total_bamboo_food}"
            # SPRING
            if includes_spring:
                row += f" | {stats.eggs_eaten}"
            row += f" | {stats.average_food:.2f}"
            # ELEPHANT_GRAVEYARD
            if includes_elephant_graveyard:
                row += f" | {stats.total_elephant_graveyard_food}"
            print(row)


# ELEPHANT_GRAVEYARD
def _print_combination_counts(
    counts: dict[tuple[str, ...], TraitCombinationStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = (
        "Trait combination | Species-rounds present | Extinctions | Total food | "
        "Plant food | Meat food"
    )
    if includes_bamboo_grove:
        header += " | Bamboo food"
    # SPRING
    if includes_spring:
        header += " | Eggs scored"
    header += (
        " | Average food/species-round | Starting population | Population lost"
        " | Starved population | Hunted population"
    )
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header += " | Food scored from the EG"
    print(header)
    for combination, stats in counts.items():
        combination_name = "No traits" if not combination else " + ".join(combination)
        row = (
            f"{combination_name} | {stats.species_rounds_present} | "
            f"{stats.times_extinct} | {stats.total_food} | "
            f"{stats.total_plant_food} | {stats.total_meat_food}"
        )
        if includes_bamboo_grove:
            row += f" | {stats.total_bamboo_food}"
        # SPRING
        if includes_spring:
            row += f" | {stats.eggs_eaten}"
        row += (
            f" | {stats.average_food_per_round:.2f} | "
            f"{stats.total_population_at_start_of_feeding} | "
            f"{stats.total_lost_population} | "
            f"{stats.starved_population} | "
            f"{stats.hunted_population} | "
            f"{stats.average_lost_population:.2f}"
        )
        # ELEPHANT_GRAVEYARD
        if includes_elephant_graveyard:
            row += f" | {stats.total_elephant_graveyard_food}"
        print(row)


# ELEPHANT_GRAVEYARD
def _print_solo_species_counts(
    counts: dict[str, SoloSpeciesStats],
    *,
    includes_bamboo_grove: bool = False,
    includes_elephant_graveyard: bool = False,
    includes_spring: bool = False,
) -> None:
    header = (
        "Solo species | Species-rounds present | Extinctions | Total food | "
        "Plant food | Meat food"
    )
    if includes_bamboo_grove:
        header += " | Bamboo food"
    # SPRING
    if includes_spring:
        header += " | Eggs scored"
    header += (
        " | Average food/species-round | Starting population | Population lost"
        " | Starved population | Hunted population"
    )
    # ELEPHANT_GRAVEYARD
    if includes_elephant_graveyard:
        header += " | Food scored from the EG"
    print(header)
    for solo_species, stats in counts.items():
        row = (
            f"{solo_species} | {stats.species_rounds_present} | "
            f"{stats.times_extinct} | {stats.total_food} | "
            f"{stats.total_plant_food} | {stats.total_meat_food}"
        )
        if includes_bamboo_grove:
            row += f" | {stats.total_bamboo_food}"
        # SPRING
        if includes_spring:
            row += f" | {stats.eggs_eaten}"
        row += (
            f" | {stats.average_food_per_round:.2f} | "
            f"{stats.total_population_at_start_of_feeding} | "
            f"{stats.total_lost_population} | "
            f"{stats.starved_population} | "
            f"{stats.hunted_population} | "
            f"{stats.average_lost_population:.2f}"
        )
        # ELEPHANT_GRAVEYARD
        if includes_elephant_graveyard:
            row += f" | {stats.total_elephant_graveyard_food}"
        print(row)


def _print_trait_performance_counts(
    counts: dict[tuple[str, tuple[str, ...]], TraitPerformanceStats],
) -> None:
    print(
        "Category | Trait or combination | Exposed player-games (round 1) | "
        "Wins | Losses | Ties | Win rate | Average score margin | "
        "Species-rounds | Extinctions | Extinction rate | "
        "Starved population | Hunted population | Food/starting population"
    )
    for (category, traits), stats in counts.items():
        name = "No traits" if not traits else " + ".join(traits)
        win_rate = "N/A" if stats.win_rate is None else f"{stats.win_rate:.2%}"
        score_margin = (
            "N/A"
            if stats.average_score_margin is None
            else f"{stats.average_score_margin:.2f}"
        )
        print(
            f"{category} | {name} | {stats.exposed_player_games} | "
            f"{stats.wins} | {stats.losses} | {stats.ties} | "
            f"{win_rate} | {score_margin} | "
            f"{stats.species_rounds_present} | {stats.times_extinct} | "
            f"{stats.extinction_rate:.2%} | "
            f"{stats.starved_population} | {stats.hunted_population} | "
            f"{stats.food_per_starting_population:.2f}"
        )


# ELEPHANT_GRAVEYARD
def _parse_counts(options: argparse.Namespace) -> AnalysisCounts:
    if getattr(options, "module_data", False):
        return ModuleDataParser().parse_folder(options.log_directory)

    trait_parser = TraitAssignmentParser()
    if getattr(options, "trait_performance", False):
        counts = trait_parser.parse_trait_performance(options.log_directory)
    elif getattr(options, "player_position", False):
        counts = trait_parser.parse_winner_loser(options.log_directory)
    elif options.solo_species:
        counts = trait_parser.parse_solo_species(options.log_directory)
    elif options.trait_combinations:
        counts = trait_parser.parse_trait_combinations(options.log_directory)
    elif options.food_by_trait:
        counts = trait_parser.parse_food_by_trait(options.log_directory)
    else:
        counts = trait_parser.parse_folder(options.log_directory)
    options.includes_elephant_graveyard = trait_parser.includes_elephant_graveyard
    options.includes_bamboo_grove = trait_parser.includes_bamboo_grove
    # SPRING
    options.includes_spring = trait_parser.includes_spring
    return counts


# ELEPHANT_GRAVEYARD
def _write_counts_csv(options: argparse.Namespace, counts: AnalysisCounts) -> list[Path]:
    if options.output is None:
        return []

    options.output.parent.mkdir(parents=True, exist_ok=True)
    with options.output.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        if getattr(options, "module_data", False):
            _write_module_data_csv(writer, counts)
        elif getattr(options, "player_position", False):
            _write_player_position_csv(
                writer,
                counts,
                includes_bamboo_grove=options.includes_bamboo_grove,
                includes_elephant_graveyard=options.includes_elephant_graveyard,
                includes_spring=options.includes_spring,
            )
        elif options.solo_species:
            _write_solo_species_csv(
                writer,
                counts,
                includes_bamboo_grove=options.includes_bamboo_grove,
                includes_elephant_graveyard=options.includes_elephant_graveyard,
                includes_spring=options.includes_spring,
            )
        elif getattr(options, "trait_performance", False):
            _write_trait_performance_csv(writer, counts)
        elif options.trait_combinations:
            _write_combination_csv(
                writer,
                counts,
                includes_bamboo_grove=options.includes_bamboo_grove,
                includes_elephant_graveyard=options.includes_elephant_graveyard,
                includes_spring=options.includes_spring,
            )
        elif options.food_by_trait:
            _write_food_csv(
                writer,
                counts,
                includes_bamboo_grove=options.includes_bamboo_grove,
                includes_elephant_graveyard=options.includes_elephant_graveyard,
                includes_spring=options.includes_spring,
            )
        else:
            _write_assignment_csv(writer, counts)

    output_paths = [options.output]
    if options.trait_combinations:
        comparison_output = options.output.with_name(
            f"{options.output.stem}_drop_one_comparisons.csv"
        )
        output_paths.extend(
            write_trait_combination_comparison(options.output, comparison_output)
        )
    return output_paths


def _save_counts(options: argparse.Namespace, counts: AnalysisCounts) -> list[Path]:
    if options.output is None:
        return []

    spreadsheet_path = options.output.with_suffix(".xlsx")
    spreadsheet_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="nature-analysis-") as temporary_directory:
        csv_options = argparse.Namespace(**vars(options))
        csv_options.output = Path(temporary_directory) / f"{spreadsheet_path.stem}.csv"
        csv_paths = _write_counts_csv(csv_options, counts)

        reports = [
            (
                csv_path,
                analysis_report_title(
                    csv_path.stem.replace("_", " ").title(),
                    options.log_directory,
                ),
            )
            for csv_path in csv_paths
        ]
        export_csv_reports_as_spreadsheet(reports, spreadsheet_path)
    return [spreadsheet_path]


# ELEPHANT_GRAVEYARD
def _display_counts(options: argparse.Namespace, counts: AnalysisCounts) -> None:
    if getattr(options, "module_data", False):
        print("Metric | Total | Average per game | Games")
        for metric, stats in counts.items():
            print(
                f"{metric} | {stats.total} | "
                f"{stats.average_per_game:.2f} | {stats.games}"
            )
    elif getattr(options, "trait_performance", False):
        _print_trait_performance_counts(counts)
    elif getattr(options, "player_position", False):
        _print_player_position_counts(
            counts,
            includes_bamboo_grove=options.includes_bamboo_grove,
            includes_elephant_graveyard=options.includes_elephant_graveyard,
            includes_spring=options.includes_spring,
        )
    elif options.solo_species:
        _print_solo_species_counts(
            counts,
            includes_bamboo_grove=options.includes_bamboo_grove,
            includes_elephant_graveyard=options.includes_elephant_graveyard,
            includes_spring=options.includes_spring,
        )
    elif options.trait_combinations:
        _print_combination_counts(
            counts,
            includes_bamboo_grove=options.includes_bamboo_grove,
            includes_elephant_graveyard=options.includes_elephant_graveyard,
            includes_spring=options.includes_spring,
        )
    elif options.food_by_trait:
        _print_food_counts(
            counts,
            includes_bamboo_grove=options.includes_bamboo_grove,
            includes_elephant_graveyard=options.includes_elephant_graveyard,
            includes_spring=options.includes_spring,
        )
    else:
        _print_assignment_counts(counts)


# ELEPHANT_GRAVEYARD
def run_analysis(
    log_directory: Path,
    output_directory: Path,
    analyses: Sequence[str],
    progress_callback: Callable[[int, int], None] | None = None,
) -> list[Path]:
    """Run selected reports and return the paths of their spreadsheets."""
    if not analyses:
        raise ValueError("Select at least one analysis.")

    unknown_analyses = set(analyses).difference(_ANALYSES)
    if unknown_analyses:
        raise ValueError(f"Unknown analysis: {', '.join(sorted(unknown_analyses))}")

    output_paths = []
    for completed, analysis in enumerate(analyses, start=1):
        flag, filename = _ANALYSES[analysis]
        options = argparse.Namespace(
            log_directory=log_directory,
            output=output_directory / filename,
            food_by_trait=flag == "food_by_trait",
            trait_combinations=flag == "trait_combinations",
            solo_species=flag == "solo_species",
            trait_performance=flag == "trait_performance",
            player_position=flag == "player_positions",
            module_data=flag == "module_data",
            includes_elephant_graveyard=False,
            includes_bamboo_grove=False,
            includes_spring=False,
        )
        counts = _parse_counts(options)
        output_paths.extend(_save_counts(options, counts))
        if progress_callback is not None:
            progress_callback(completed, len(analyses))
    return output_paths


def main() -> int:
    """Parse game logs and print or export trait assignment counts."""
    parser = argparse.ArgumentParser(
        description="Count trait assignments by winner and loser across game logs."
    )
    parser.add_argument(
        "log_directory",
        type=Path,
        help="folder containing game logs; subfolders are searched recursively",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="also save the summary as an XLSX spreadsheet",
    )
    analysis_group = parser.add_mutually_exclusive_group()
    analysis_group.add_argument(
        "--food-by-trait",
        action="store_true",
        help="report trait-bearing species counts and their average food by round",
    )
    analysis_group.add_argument(
        "--trait-combinations",
        action="store_true",
        help="report round, extinction, food, and population stats by trait combination",
    )
    analysis_group.add_argument(
        "--solo-species",
        action="store_true",
        help="report round, extinction, food, and population stats by Solo species card",
    )
    analysis_group.add_argument(
        "--trait-performance",
        action="store_true",
        help=(
            "compare round-one trait exposure with game outcomes and aggregate "
            "feeding efficiency and survival"
        ),
    )
    analysis_group.add_argument(
        "--player-positions",
        "--winner-loser",
        action="store_true",
        help="compare player stats by win, loss, or tie and starting position",
    )
    analysis_group.add_argument(
        "--module-data",
        action="store_true",
        help="report module-specific data across completed games",
    )
    options = parser.parse_args()

    try:
        counts = _parse_counts(options)
    except ValueError as error:
        parser.error(str(error))

    output_paths = _save_counts(options, counts)
    _display_counts(options, counts)

    for output_path in output_paths:
        print(f"Spreadsheet saved to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
