"""Compare trait combinations with their one-trait-smaller subsets."""

import argparse
from pathlib import Path

from ..analysis.trait_combination_comparison import (
    write_trait_combination_comparison,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Compare each trait combination in a CSV with the combinations "
            "formed by removing one trait."
        )
    )
    parser.add_argument(
        "input_csv",
        type=Path,
        help="trait_combinations.csv produced by analyze_traits",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help=(
            "detailed-comparison CSV path; defaults to "
            "<input>_drop_one_comparisons.csv; a removed-trait averages CSV "
            "is also created beside the input"
        ),
    )
    options = parser.parse_args()
    output_csv = options.output or options.input_csv.with_name(
        f"{options.input_csv.stem}_drop_one_comparisons.csv"
    )
    try:
        output_paths = write_trait_combination_comparison(
            options.input_csv,
            output_csv,
        )
    except (OSError, ValueError) as error:
        parser.error(str(error))

    for output_path in output_paths:
        print(f"CSV saved to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
