"""Compare observed trait combinations with their one-trait-smaller subsets."""

import csv
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

_REQUIRED_COLUMNS = {
    "trait_combination",
    "species_rounds_present",
    "times_extinct",
    "total_food",
    "total_population_at_start_of_feeding",
}
_SUMMARY_METRICS = (
    "average_food_difference",
    "extinction_rate_difference",
    "food_per_starting_population_difference",
)
_RATE_METRICS = {
    "combination_extinction_rate",
    "subset_extinction_rate",
    "extinction_rate_difference",
}


@dataclass(frozen=True, slots=True)
class TraitCombinationRecord:
    traits: tuple[str, ...]
    species_rounds_present: int
    times_extinct: int
    total_food: int
    total_population_at_start_of_feeding: int

    @property
    def average_food_per_species_round(self) -> float:
        return self.total_food / self.species_rounds_present

    @property
    def extinction_rate(self) -> float:
        return self.times_extinct / self.species_rounds_present

    @property
    def food_per_starting_population(self) -> float | None:
        if self.total_population_at_start_of_feeding == 0:
            return None
        return self.total_food / self.total_population_at_start_of_feeding


@dataclass(frozen=True, slots=True)
class TraitCombinationComparison:
    combination: TraitCombinationRecord
    removed_trait: str
    subset: TraitCombinationRecord | None


def _parse_combination(value: str, *, csv_path: Path, line_number: int) -> tuple[str, ...]:
    if value.strip().casefold() == "no traits":
        return ()
    traits = tuple(sorted(part.strip() for part in value.split(" + ")))
    if not traits or any(not trait for trait in traits):
        raise ValueError(
            f"Invalid trait_combination at {csv_path}:{line_number}: {value!r}"
        )
    return traits


def _parse_nonnegative_int(
    row: dict[str, str],
    column: str,
    *,
    csv_path: Path,
    line_number: int,
) -> int:
    value = row.get(column, "")
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(
            f"Expected a nonnegative integer in {column!r} "
            f"at {csv_path}:{line_number}, got {value!r}"
        ) from error
    if parsed < 0:
        raise ValueError(
            f"Expected a nonnegative integer in {column!r} "
            f"at {csv_path}:{line_number}, got {value!r}"
        )
    return parsed


def read_trait_combinations(csv_path: Path) -> dict[tuple[str, ...], TraitCombinationRecord]:
    """Read the required raw counts from a trait-combinations CSV."""
    records: dict[tuple[str, ...], TraitCombinationRecord] = {}
    with csv_path.open(encoding="utf-8-sig", newline="") as input_file:
        reader = csv.DictReader(input_file)
        fieldnames = set(reader.fieldnames or ())
        missing_columns = _REQUIRED_COLUMNS.difference(fieldnames)
        if missing_columns:
            raise ValueError(
                f"{csv_path} is missing required columns: "
                f"{', '.join(sorted(missing_columns))}"
            )

        for line_number, row in enumerate(reader, start=2):
            combination_value = row.get("trait_combination")
            if combination_value is None:
                raise ValueError(
                    f"Missing trait_combination at {csv_path}:{line_number}"
                )
            traits = _parse_combination(
                combination_value,
                csv_path=csv_path,
                line_number=line_number,
            )
            species_rounds = _parse_nonnegative_int(
                row,
                "species_rounds_present",
                csv_path=csv_path,
                line_number=line_number,
            )
            times_extinct = _parse_nonnegative_int(
                row,
                "times_extinct",
                csv_path=csv_path,
                line_number=line_number,
            )
            total_food = _parse_nonnegative_int(
                row,
                "total_food",
                csv_path=csv_path,
                line_number=line_number,
            )
            starting_population = _parse_nonnegative_int(
                row,
                "total_population_at_start_of_feeding",
                csv_path=csv_path,
                line_number=line_number,
            )
            if species_rounds == 0:
                raise ValueError(
                    f"species_rounds_present must be positive "
                    f"at {csv_path}:{line_number}"
                )
            if times_extinct > species_rounds:
                raise ValueError(
                    f"times_extinct exceeds species_rounds_present "
                    f"at {csv_path}:{line_number}"
                )
            if traits in records:
                raise ValueError(
                    f"Duplicate trait combination {combination_value!r} "
                    f"at {csv_path}:{line_number}"
                )
            records[traits] = TraitCombinationRecord(
                traits=traits,
                species_rounds_present=species_rounds,
                times_extinct=times_extinct,
                total_food=total_food,
                total_population_at_start_of_feeding=starting_population,
            )

    if not records:
        raise ValueError(f"No trait-combination rows found in {csv_path}")
    return records


def compare_trait_combinations(
    records: Mapping[tuple[str, ...], TraitCombinationRecord],
) -> list[TraitCombinationComparison]:
    """Compare every combination with each distinct one-trait-deleted subset."""
    comparisons: list[TraitCombinationComparison] = []
    for traits, combination in sorted(records.items()):
        for removed_trait in sorted(set(traits)):
            subset_traits = list(traits)
            subset_traits.remove(removed_trait)
            comparisons.append(
                TraitCombinationComparison(
                    combination=combination,
                    removed_trait=removed_trait,
                    subset=records.get(tuple(subset_traits)),
                )
            )
    return comparisons


def _format_number(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.4f}"


def _format_rate(value: float | None) -> str:
    if value is None:
        return ""
    return f"{value:.4%}"


def _difference(value: float | None, baseline: float | None) -> float | None:
    if value is None or baseline is None:
        return None
    return value - baseline


def _comparison_numeric_values(
    comparison: TraitCombinationComparison,
) -> dict[str, float | None]:
    combination = comparison.combination
    subset = comparison.subset
    average_food = combination.average_food_per_species_round
    extinction_rate = combination.extinction_rate
    food_per_population = combination.food_per_starting_population
    if subset is None:
        subset_average_food = None
        subset_extinction_rate = None
        subset_food_per_population = None
    else:
        subset_average_food = subset.average_food_per_species_round
        subset_extinction_rate = subset.extinction_rate
        subset_food_per_population = subset.food_per_starting_population
    return {
        "combination_species_rounds": float(combination.species_rounds_present),
        "subset_species_rounds": (
            None if subset is None else float(subset.species_rounds_present)
        ),
        "combination_average_food_per_species_round": average_food,
        "subset_average_food_per_species_round": subset_average_food,
        "average_food_difference": _difference(average_food, subset_average_food),
        "combination_extinction_rate": extinction_rate,
        "subset_extinction_rate": subset_extinction_rate,
        "extinction_rate_difference": _difference(
            extinction_rate,
            subset_extinction_rate,
        ),
        "combination_food_per_starting_population": food_per_population,
        "subset_food_per_starting_population": subset_food_per_population,
        "food_per_starting_population_difference": _difference(
            food_per_population,
            subset_food_per_population,
        ),
    }


def write_trait_combination_comparison(
    input_csv: Path,
    output_csv: Path,
) -> tuple[Path, Path, Path]:
    """Write detailed comparisons and summaries grouped by removed trait and pair."""
    summary_csv = input_csv.with_name(
        f"{input_csv.stem}_removed_trait_averages.csv"
    )
    pair_averages_csv = input_csv.with_name(
        f"{input_csv.stem}_pair_averages.csv"
    )
    output_paths = (
        output_csv.resolve(),
        summary_csv.resolve(),
        pair_averages_csv.resolve(),
    )
    if input_csv.resolve() in output_paths:
        raise ValueError("Output CSVs must be different from the input CSV.")
    if len(set(output_paths)) != len(output_paths):
        raise ValueError("Output CSV paths must be different from each other.")

    records = read_trait_combinations(input_csv)
    comparisons = compare_trait_combinations(records)
    _write_comparison_details(comparisons, output_csv)
    _write_removed_trait_averages(comparisons, summary_csv)
    _write_pair_averages(comparisons, pair_averages_csv)
    return output_csv, summary_csv, pair_averages_csv


def _write_comparison_details(
    comparisons: list[TraitCombinationComparison],
    output_csv: Path,
) -> None:
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            (
                "combination",
                "removed_trait",
                "subset_combination",
                "combination_species_rounds",
                "subset_species_rounds",
                "combination_average_food_per_species_round",
                "subset_average_food_per_species_round",
                "average_food_difference",
                "combination_extinction_rate",
                "subset_extinction_rate",
                "extinction_rate_difference",
                "combination_food_per_starting_population",
                "subset_food_per_starting_population",
                "food_per_starting_population_difference",
                "comparison_status",
            )
        )
        for comparison in comparisons:
            combination = comparison.combination
            subset = comparison.subset
            average_food = combination.average_food_per_species_round
            extinction_rate = combination.extinction_rate
            food_per_population = combination.food_per_starting_population
            writer.writerow(
                (
                    _format_combination(combination.traits),
                    comparison.removed_trait,
                    "" if subset is None else _format_combination(subset.traits),
                    combination.species_rounds_present,
                    "" if subset is None else subset.species_rounds_present,
                    _format_number(average_food),
                    (
                        ""
                        if subset is None
                        else _format_number(subset.average_food_per_species_round)
                    ),
                    (
                        ""
                        if subset is None
                        else _format_number(
                            average_food - subset.average_food_per_species_round
                        )
                    ),
                    _format_rate(extinction_rate),
                    "" if subset is None else _format_rate(subset.extinction_rate),
                    (
                        ""
                        if subset is None
                        else _format_rate(
                            extinction_rate - subset.extinction_rate,
                        )
                    ),
                    _format_number(food_per_population),
                    (
                        ""
                        if subset is None
                        else _format_number(subset.food_per_starting_population)
                    ),
                    (
                        ""
                        if subset is None
                        else _format_number(
                            _difference(
                                food_per_population,
                                subset.food_per_starting_population,
                            )
                        )
                    ),
                    "subset_missing" if subset is None else "available",
                )
            )


def _write_removed_trait_averages(
    comparisons: list[TraitCombinationComparison],
    summary_csv: Path,
) -> None:
    grouped: defaultdict[str, list[TraitCombinationComparison]] = defaultdict(list)
    for comparison in comparisons:
        grouped[comparison.removed_trait].append(comparison)

    summary_csv.parent.mkdir(parents=True, exist_ok=True)
    with summary_csv.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            (
                "removed_trait",
                "comparison_count",
                "available_comparison_count",
                "missing_subset_count",
                *(f"mean_{metric}" for metric in _SUMMARY_METRICS),
            )
        )
        for removed_trait, trait_comparisons in sorted(grouped.items()):
            metric_values: defaultdict[str, list[float]] = defaultdict(list)
            for comparison in trait_comparisons:
                for metric, value in _comparison_numeric_values(comparison).items():
                    if value is not None:
                        metric_values[metric].append(value)
            means = {
                metric: sum(values) / len(values) if values else None
                for metric, values in metric_values.items()
            }
            writer.writerow(
                (
                    removed_trait,
                    len(trait_comparisons),
                    sum(comparison.subset is not None for comparison in trait_comparisons),
                    sum(comparison.subset is None for comparison in trait_comparisons),
                    *(
                        _format_summary_metric(metric, means.get(metric))
                        for metric in _SUMMARY_METRICS
                    ),
                )
            )


def _write_pair_averages(
    comparisons: list[TraitCombinationComparison],
    output_csv: Path,
) -> None:
    grouped: defaultdict[tuple[str, ...], list[TraitCombinationComparison]] = (
        defaultdict(list)
    )
    for comparison in comparisons:
        if comparison.subset is not None and len(comparison.subset.traits) == 2:
            grouped[comparison.subset.traits].append(comparison)

    output_csv.parent.mkdir(parents=True, exist_ok=True)
    with output_csv.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.writer(output_file)
        writer.writerow(
            (
                "trait_pair",
                "comparison_count",
                "mean_average_food_difference",
                "mean_extinction_rate_difference",
                "mean_food_per_starting_population_difference",
            )
        )
        for pair, pair_comparisons in sorted(grouped.items()):
            metric_values: defaultdict[str, list[float]] = defaultdict(list)
            for comparison in pair_comparisons:
                for metric, value in _comparison_numeric_values(comparison).items():
                    if value is not None and metric in _SUMMARY_METRICS:
                        metric_values[metric].append(value)
            means = {
                metric: sum(values) / len(values) if values else None
                for metric, values in metric_values.items()
            }
            writer.writerow(
                (
                    _format_combination(pair),
                    len(pair_comparisons),
                    *(
                        _format_summary_metric(metric, means.get(metric))
                        for metric in _SUMMARY_METRICS
                    ),
                )
            )


def _format_summary_metric(metric: str, value: float | None) -> str:
    if metric in _RATE_METRICS:
        return _format_rate(value)
    return _format_number(value)


def _format_combination(traits: tuple[str, ...]) -> str:
    return "No traits" if not traits else " + ".join(traits)
