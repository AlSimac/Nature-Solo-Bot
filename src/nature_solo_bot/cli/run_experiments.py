"""Command-line entry point for running simulation batches."""

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from ..experiments import BatchRunner
from ..game.model.minimodules import Minimodules
from ..game.model.modules import MODULE_DEFINITIONS
from ..game.model.state import Difficulty


class RunExperiments:
    """Parse command-line options and run a simulation batch."""

    @staticmethod
    def run(arguments: Sequence[str] | None = None) -> int:
        parser = argparse.ArgumentParser(
            description="Run a batch of Nature Solo games and log each game."
        )
        parser.add_argument(
            "--games",
            type=int,
            default=10000,
            help="number of games to run (default: 10000)",
        )
        parser.add_argument(
            "--start-seed",
            type=int,
            default=1,
            help="seed for the first game; subsequent games use consecutive seeds",
        )
        parser.add_argument(
            "--difficulty",
            choices=("easiest", "easy", "medium", "hard", "hardest"),
            default="medium",
            help="game difficulty (default: medium)",
        )
        parser.add_argument(
            "--module",
            nargs="+",
            choices=tuple(MODULE_DEFINITIONS),
            metavar="MODULE",
            help="one or more game modules to include",
        )
        parser.add_argument(
            "--minimodule",
            nargs="+",
            choices=tuple(minimodule.value for minimodule in Minimodules),
            metavar="MINIMODULE",
            help="one or more minimodules to include",
        )
        parser.add_argument(
            "--nature-promo",
            action="store_true",
            help="include Promo cards in the Nature deck",
        )
        parser.add_argument(
            "--module-promo",
            nargs="+",
            choices=tuple(MODULE_DEFINITIONS),
            metavar="MODULE",
            help="include Promo cards for one or more selected modules",
        )
        parser.add_argument(
            "--output-dir",
            help="directory for game logs (defaults under output/Nature/<difficulty>)",
        )
        options = parser.parse_args(arguments)
        if options.games <= 0:
            parser.error("--games must be greater than zero")
        if options.module_promo and not options.module:
            parser.error("--module-promo requires --module")
        if options.module_promo and not set(options.module_promo).issubset(options.module):
            parser.error("--module-promo modules must also be selected with --module")

        difficulties = {
            "easiest": Difficulty.EASIEST,
            "easy": Difficulty.EASY,
            "medium": Difficulty.MEDIUM,
            "hard": Difficulty.HARD,
            "hardest": Difficulty.HARDEST,
        }
        default_output_path = (
            Path("output")
            / "Nature"
            / options.difficulty
            / ("promo" if options.nature_promo or options.module_promo else "core")
        )
        if options.module:
            default_output_path /= "+".join(options.module)
        if options.minimodule:
            minimodule_ids = [
                Minimodules(minimodule).name.lower()
                for minimodule in options.minimodule
            ]
            default_output_path /= "+".join(minimodule_ids)
        output_directory = options.output_dir or str(default_output_path)
        log_paths = BatchRunner(
            game_count=options.games,
            start_seed=options.start_seed,
            difficulty=difficulties[options.difficulty],
            modules=options.module,
            minimodules=options.minimodule,
            promo_modules=options.module_promo,
            nature_promo=options.nature_promo,
        ).run(output_directory)
        print(f"Saved {len(log_paths)} game logs to {output_directory}")
        return 0

    @staticmethod
    def run_loop() -> int:
        """Run batches for every difficulty, both with and without promo cards."""
        for difficulty in Difficulty:
            difficulty_name = difficulty.name.lower()

            for nature_promo in (False, True):
                arguments = [
                    "--difficulty",
                    difficulty_name,
                    "--output-dir",
                    str(
                        Path("output")
                        / "Nature"
                        / difficulty_name
                        / ("promo" if nature_promo else "core")
                    ),
                ]

                if nature_promo:
                    arguments.append("--nature-promo")

                exit_code = RunExperiments.run(arguments)

                if exit_code != 0:
                    return exit_code

        return 0


def main() -> int:
    """Run the CLI using the process command-line arguments."""
    if len(sys.argv) > 1:
        return RunExperiments.run()

    return RunExperiments.run_loop()


if __name__ == "__main__":
    raise SystemExit(main())
