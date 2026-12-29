"""Count trait assignments and feeding outcomes across game logs."""

import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from ..const import BAMBOO_GROVE

_ASSIGNMENT_PATTERN = re.compile(r"^\s*(?P<player>[^:]+): .* -> S\d+ trait '(?P<trait>[^']+)'$")
_ROUND_PATTERN = re.compile(r"^ROUND (?P<round>\d+) - (?P<phase>[A-Z]+)$")
_SPECIES_BOARD_PATTERN = re.compile(
    r"^\s+(?P<species>S\d+) .+ population=(?P<population>\d+), " r"traits=\[(?P<traits>[^]]*)\]"
)
_PLAYER_HAND_PATTERN = re.compile(r"^\s*(?P<player>[^:]+) hand:")
_SOLO_SPECIES_BOARD_PATTERN = re.compile(
    r"^\s+(?P<species>S\d+) (?P<solo_species>.+?) \(.*?population="
    r"(?P<population>\d+), traits=\["
)
_FOOD_EATEN_PATTERN = re.compile(
    r"\b(?P<species>S\d+) ate (?P<amount>\d+) "
    r"(?P<food_type>plant|meat|bamboo|egg) food\b"
)
# ELEPHANT_GRAVEYARD
_ELEPHANT_GRAVEYARD_EATEN_PATTERN = re.compile(
    r"\b(?P<species>S\d+) ate (?P<amount>\d+) meat food "
    r"\(Elephant Graveyard\)"
)
_FEEDING_SUMMARY_PATTERN = re.compile(
    r"^\s+[^:]+:\s+(?P<species>S\d+) (?P<solo_species>.+?) ate "
    r"(?P<amount>\d+) food \((?P<plant>\d+) plant, (?P<meat>\d+) meat"
    r"(?:, (?P<bamboo>\d+) bamboo)?(?:, (?P<egg>\d+) egg)?\); population "
    r"\d+ to (?P<population>\d+|extinct)$"
)
_BAMBOO_SCORING_PATTERN = re.compile(
    r"^\s+(?P<species>S\d+) bamboo food:\s+"
    r"(?P<amount>\d+) (?P<outcome>scored|stored|discarded)$"
)
_STORED_BAMBOO_SCORING_PATTERN = re.compile(
    r"^\s+(?P<species>S\d+) stored bamboo food:\s+"
    r"(?P<amount>\d+) scored$"
)
_SCORED_FOOD_PATTERN = re.compile(
    r"^\s+(?P<species>S\d+) scored food:\s+"
    r"(?P<plant>\d+) plant, (?P<meat>\d+) meat, (?P<bamboo>\d+) bamboo"
    r"(?:, (?P<egg>\d+) egg)?$"
)
_FINAL_SCORES_PATTERN = re.compile(r"^Completed rounds: \d+; final scores: (?P<scores>.+)$")
_STARVED_PATTERN = re.compile(
    r"\b(?P<species>S\d+) starved \((?P<before>\d+) -> (?P<after>\d+|extinct)\)"
)
_HUNT_PATTERN = re.compile(r"\(hunt;\s*(?P<prey>[^)]+)\)")
_HUNT_LOSS_PATTERN = re.compile(r"\b(?P<species>S\d+) -(?P<amount>\d+) pop\b")


@dataclass(slots=True)
class TraitAssignmentCounts:
    """Number of times a trait was assigned by winners and by losers."""

    winner: int = 0
    loser: int = 0
    tied: int = 0


@dataclass(slots=True)
class TraitRoundFoodStats:
    """Species count and cumulative scored food types for one trait per round."""

    species_count: int = 0
    total_food: int = 0
    total_plant_food: int = 0
    total_meat_food: int = 0
    total_bamboo_food: int = 0
    # SPRING
    eggs_eaten: int = 0
    # ELEPHANT_GRAVEYARD
    total_elephant_graveyard_food: int = 0

    @property
    def average_food(self) -> float:
        """Average food scored per species carrying the trait that round."""
        if self.species_count == 0:
            return 0.0
        return self.total_food / self.species_count


@dataclass(slots=True)
class TraitCombinationStats:
    """Round, scored-food, extinction, and population totals for one combination."""

    species_rounds_present: int = 0
    times_extinct: int = 0
    total_food: int = 0
    total_plant_food: int = 0
    total_meat_food: int = 0
    total_bamboo_food: int = 0
    # SPRING
    eggs_eaten: int = 0
    total_population_at_start_of_feeding: int = 0
    total_lost_population: int = 0
    starved_population: int = 0
    hunted_population: int = 0
    # ELEPHANT_GRAVEYARD
    total_elephant_graveyard_food: int = 0

    @property
    def average_food_per_round(self) -> float:
        """Average food scored by a species carrying this combination per round."""
        if self.species_rounds_present == 0:
            return 0.0
        return self.total_food / self.species_rounds_present

    @property
    def average_lost_population(self) -> float:
        """Average lost population by a species carrying this combination per round."""
        if self.species_rounds_present == 0:
            return 0.0

        return self.total_lost_population / self.species_rounds_present

    @property
    def extinction_rate(self) -> float:
        """Extinction rate of a species carrying this combination per round."""
        if self.species_rounds_present == 0:
            return 0.0

        return self.times_extinct / self.species_rounds_present


@dataclass(slots=True)
class TraitPerformanceStats:
    """Outcome and feeding metrics for one trait or exact trait combination."""

    exposed_player_games: int = 0
    wins: int = 0
    losses: int = 0
    ties: int = 0
    total_score_margin: int = 0
    species_rounds_present: int = 0
    times_extinct: int = 0
    total_food: int = 0
    total_population_at_start_of_feeding: int = 0
    starved_population: int = 0
    hunted_population: int = 0

    @property
    def win_rate(self) -> float | None:
        """Win fraction among decisive exposed player-games."""
        decisive_games = self.wins + self.losses
        if decisive_games == 0:
            return None
        return self.wins / decisive_games

    @property
    def average_score_margin(self) -> float | None:
        """Average final score difference across exposed player-games."""
        if self.exposed_player_games == 0:
            return None
        return self.total_score_margin / self.exposed_player_games

    @property
    def extinction_rate(self) -> float:
        """Extinctions divided by species-rounds present."""
        if self.species_rounds_present == 0:
            return 0.0
        return self.times_extinct / self.species_rounds_present

    @property
    def food_per_starting_population(self) -> float:
        """Food scored per unit of population at feeding start."""
        if self.total_population_at_start_of_feeding == 0:
            return 0.0
        return self.total_food / self.total_population_at_start_of_feeding


@dataclass(slots=True)
class SoloSpeciesStats:
    """Round, scored-food, extinction, and population totals for one Solo species."""

    species_rounds_present: int = 0
    times_extinct: int = 0
    total_food: int = 0
    total_plant_food: int = 0
    total_meat_food: int = 0
    total_bamboo_food: int = 0
    # SPRING
    eggs_eaten: int = 0
    total_population_at_start_of_feeding: int = 0
    total_lost_population: int = 0
    starved_population: int = 0
    hunted_population: int = 0
    # ELEPHANT_GRAVEYARD
    total_elephant_graveyard_food: int = 0

    @property
    def average_food_per_round(self) -> float:
        """Average food scored by a species per round it was present."""
        if self.species_rounds_present == 0:
            return 0.0
        return self.total_food / self.species_rounds_present

    @property
    def average_lost_population(self) -> float:
        """Average lost population by a species carrying this combination per round."""
        if self.species_rounds_present == 0:
            return 0.0

        return self.total_lost_population / self.species_rounds_present

    @property
    def extinction_rate(self) -> float:
        """Extinction rate of a species carrying this combination per round."""
        if self.species_rounds_present == 0:
            return 0.0

        return self.times_extinct / self.species_rounds_present


@dataclass(slots=True)
class PlayerOutcomeStats:
    """Game totals for players grouped by winning or losing outcome."""

    first_player_count: int = 0
    second_player_count: int = 0
    total_food: int = 0
    plant_food: int = 0
    meat_food: int = 0
    bamboo_food: int = 0
    # SPRING
    eggs_eaten: int = 0
    # ELEPHANT_GRAVEYARD
    elephant_graveyard_food: int = 0
    total_population_given: int = 0
    total_population_lost: int = 0
    starved_population: int = 0
    hunted_population: int = 0
    total_species: int = 0
    extinct_species: int = 0
    trait_round_copies: Counter[str] = field(default_factory=Counter)

    @property
    def extinction_rate(self) -> float:
        """Fraction of this outcome group's species that became extinct."""
        if self.total_species == 0:
            return 0.0
        return self.extinct_species / self.total_species

    @property
    def most_played_traits(self) -> list[tuple[str, int]]:
        """Traits with the highest number of copies present across species-rounds."""
        if not self.trait_round_copies:
            return []
        highest_count = max(self.trait_round_copies.values())
        return sorted(
            (trait, count)
            for trait, count in self.trait_round_copies.items()
            if count == highest_count
        )


@dataclass(slots=True)
class _FoodTotals:
    plant: int = 0
    meat: int = 0
    bamboo: int = 0
    # SPRING
    egg: int = 0
    # ELEPHANT_GRAVEYARD
    elephant_graveyard: int = 0

    # ELEPHANT_GRAVEYARD
    @property
    def total(self) -> int:
        # SPRING
        return self.plant + self.meat + self.bamboo + self.egg

    def add(self, food_type: str, amount: int) -> None:
        setattr(self, food_type, getattr(self, food_type) + amount)


class TraitAssignmentParser:
    """Aggregate successful trait assignments across game log files."""

    def __init__(self) -> None:
        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False

    def parse_folder(self, folder: str | Path) -> dict[str, TraitAssignmentCounts]:
        """Parse game logs under ``folder``, recursively, and count assignments.

        Counts traits attached during adaptation and traits granted by solo
        species during the first preparation. Merely having or triggering a
        trait is not counted as a new assignment.
        """
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False
        totals: defaultdict[str, TraitAssignmentCounts] = defaultdict(TraitAssignmentCounts)
        for log_path in log_paths:
            self._parse_log(log_path, totals)

        return dict(sorted(totals.items()))

    def parse_food_by_trait(
        self,
        folder: str | Path,
    ) -> dict[str, dict[int, TraitRoundFoodStats]]:
        """Aggregate trait-bearing species and their scored food, by round.

        A species qualifies if it has one or more copies of a trait on its
        board at the end of adaptation. Food is summed across that species'
        scored plant, meat, and bamboo food, plus eggs when Spring is enabled.
        Qualifying species that score no food are included in the average with
        a food total of zero.
        """
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False
        totals: defaultdict[str, defaultdict[int, TraitRoundFoodStats]] = defaultdict(
            lambda: defaultdict(TraitRoundFoodStats)
        )
        round_numbers: set[int] = set()
        for log_path in log_paths:
            round_numbers.update(self._parse_food_log(log_path, totals))

        return {
            trait: {round_number: rounds[round_number] for round_number in sorted(round_numbers)}
            for trait, rounds in sorted(totals.items())
        }

    def parse_trait_combinations(
        self,
        folder: str | Path,
    ) -> dict[tuple[str, ...], TraitCombinationStats]:
        """Aggregate exact trait combinations across all logged species-rounds.

        Each species-round counts once, including species with no traits (the
        empty tuple). Repeated copies of a trait are preserved as part of the
        combination (for example, ``("Fast", "Fast")`` is distinct from
        ``("Fast",)``). Population loss is the difference between population
        after adaptation and the surviving population after feeding; an extinct
        species has zero surviving population.
        """
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False
        totals: defaultdict[tuple[str, ...], TraitCombinationStats] = defaultdict(
            TraitCombinationStats
        )
        for log_path in log_paths:
            self._parse_combination_log(log_path, totals)
        return dict(sorted(totals.items()))

    def parse_solo_species(
        self,
        folder: str | Path,
    ) -> dict[str, SoloSpeciesStats]:
        """Aggregate round, food, extinction, and population stats per Solo card."""
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False
        totals: defaultdict[str, SoloSpeciesStats] = defaultdict(SoloSpeciesStats)
        for log_path in log_paths:
            self._parse_solo_species_log(log_path, totals)
        return dict(sorted(totals.items()))

    def parse_trait_performance(
        self,
        folder: str | Path,
    ) -> dict[tuple[str, tuple[str, ...]], TraitPerformanceStats]:
        """Aggregate player outcomes and feeding metrics by trait and combination.

        Player-game outcomes use traits on the round-one post-adaptation board;
        feeding metrics use every species-round where the trait or combination
        was present.
        """
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        self.includes_spring = False
        totals: defaultdict[
            tuple[str, tuple[str, ...]], TraitPerformanceStats
        ] = defaultdict(TraitPerformanceStats)
        for log_path in log_paths:
            self._parse_trait_performance_log(log_path, totals)
        return dict(sorted(totals.items()))

    def parse_winner_loser(
        self,
        folder: str | Path,
    ) -> dict[str, PlayerOutcomeStats]:
        """Aggregate game stats for winners and losers across logged games."""
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        # ELEPHANT_GRAVEYARD
        self.includes_elephant_graveyard = False
        self.includes_bamboo_grove = False
        # SPRING
        self.includes_spring = False
        totals = {
            "winning_player": PlayerOutcomeStats(),
            "losing_player": PlayerOutcomeStats(),
            "tied_player": PlayerOutcomeStats(),
        }
        for log_path in log_paths:
            winner, first_player, player_stats = self._parse_player_outcome_log(
                log_path
            )
            for player, game_stats in player_stats.items():
                if winner == "None":
                    outcome = "tied_player"
                elif player == winner:
                    outcome = "winning_player"
                else:
                    outcome = "losing_player"
                self._merge_player_outcome_stats(
                    totals[outcome],
                    game_stats,
                    is_first_player=player == first_player,
                )
        return totals

    def _parse_player_outcome_log(
        self,
        log_path: Path,
    ) -> tuple[str, str, dict[str, PlayerOutcomeStats]]:
        players, winner, _ = self._read_log(log_path)
        if len(players) != 2 or len(set(players)) != 2 or not all(players):
            raise ValueError(f"Expected two player names in {log_path}")
        if winner != "None" and winner not in players:
            raise ValueError(f"Winner is missing or does not match Players in {log_path}")

        first_player = next(
            (
                line.removeprefix("First player: ").strip()
                for line in log_path.read_text(encoding="utf-8").splitlines()
                if line.startswith("First player: ")
            ),
            None,
        )
        if first_player is None:
            raise ValueError(f"First player is missing in {log_path}")
        if first_player not in players:
            raise ValueError(f"Unknown first player {first_player!r} in {log_path}")

        sections = self._read_round_sections(log_path)
        if not sections:
            raise ValueError(f"No round data found in {log_path}")
        player_stats = {player: PlayerOutcomeStats() for player in players}
        previous_survivors: dict[str, int] = {}
        species_owners: dict[str, str] = {}
        seen_species: set[str] = set()
        extinct_species: set[str] = set()
        for round_number, round_sections in sections.items():
            previous_survivors, round_extinctions = self._parse_player_outcome_round(
                log_path,
                round_number,
                round_sections,
                player_stats,
                species_owners,
                seen_species,
                previous_survivors,
            )
            extinct_species.update(round_extinctions)

        for species_id in extinct_species:
            owner = species_owners[species_id]
            player_stats[owner].extinct_species += 1
        return winner, first_player, player_stats

    def _parse_trait_performance_log(
        self,
        log_path: Path,
        totals: defaultdict[tuple[str, tuple[str, ...]], TraitPerformanceStats],
    ) -> None:
        players, winner, _ = self._read_log(log_path)
        if len(players) != 2 or len(set(players)) != 2 or not all(players):
            raise ValueError(f"Expected two player names in {log_path}")
        if winner != "None" and winner not in players:
            raise ValueError(f"Winner is missing or does not match Players in {log_path}")

        scores = self._read_final_scores(log_path, players)
        sections = self._read_round_sections(log_path)
        if not sections:
            raise ValueError(f"No round data found in {log_path}")
        self._record_round_one_trait_exposures(
            log_path,
            players,
            winner,
            scores,
            sections,
            totals,
        )
        self._record_trait_feeding_stats(log_path, sections, totals)

    def _record_round_one_trait_exposures(
        self,
        log_path: Path,
        players: list[str],
        winner: str,
        scores: dict[str, int],
        sections: dict[int, dict[str, list[str]]],
        totals: defaultdict[tuple[str, tuple[str, ...]], TraitPerformanceStats],
    ) -> None:
        first_round = sections.get(1)
        if first_round is None or "ADAPTATION" not in first_round:
            raise ValueError(f"Missing round-one adaptation data in {log_path}")

        first_round_species = self._read_player_species_states(first_round["ADAPTATION"])
        if not first_round_species:
            raise ValueError(f"Missing round-one post-adaptation species board in {log_path}")

        exposures: defaultdict[str, set[tuple[str, tuple[str, ...]]]] = defaultdict(set)
        for player, traits, _ in first_round_species.values():
            combination = tuple(sorted(traits))
            exposures[player].add(("combination", combination))
            exposures[player].update(("trait", (trait,)) for trait in set(traits))

        for player in players:
            opponent = next(name for name in players if name != player)
            for category in exposures[player]:
                stats = totals[category]
                stats.exposed_player_games += 1
                stats.total_score_margin += scores[player] - scores[opponent]
                if winner == "None":
                    stats.ties += 1
                elif player == winner:
                    stats.wins += 1
                else:
                    stats.losses += 1

    def _record_trait_feeding_stats(
        self,
        log_path: Path,
        sections: dict[int, dict[str, list[str]]],
        totals: defaultdict[tuple[str, tuple[str, ...]], TraitPerformanceStats],
    ) -> None:
        for round_number, round_sections in sections.items():
            if "ADAPTATION" not in round_sections or "FEEDING" not in round_sections:
                raise ValueError(
                    f"Incomplete adaptation or feeding data in {log_path} "
                    f"for round {round_number}"
                )
            starting_species = self._read_player_species_states(
                round_sections["ADAPTATION"]
            )
            if not starting_species:
                raise ValueError(
                    f"Missing post-adaptation species board in {log_path}, "
                    f"round {round_number}"
                )
            surviving_species = self._read_species_states(round_sections["FEEDING"])
            starved_population, hunted_population = (
                self._read_population_loss_causes(round_sections["FEEDING"])
            )
            traits_by_species = {
                species_id: set(traits)
                for species_id, (_, traits, _) in starting_species.items()
            }
            food_by_species = self._read_food_totals(
                round_sections["FEEDING"],
                round_sections.get("SCORING"),
                traits_by_species,
            )
            for species_id, (_, traits, starting_population) in starting_species.items():
                surviving_population = surviving_species.get(species_id)
                extinct = surviving_population is None
                species_food = food_by_species[species_id]
                categories = {("combination", tuple(sorted(traits)))}
                categories.update(("trait", (trait,)) for trait in set(traits))
                for category in categories:
                    stats = totals[category]
                    stats.species_rounds_present += 1
                    stats.total_food += species_food.total
                    stats.total_population_at_start_of_feeding += starting_population
                    stats.starved_population += starved_population.get(species_id, 0)
                    stats.hunted_population += hunted_population.get(species_id, 0)
                    stats.times_extinct += int(extinct)

    @staticmethod
    def _read_final_scores(log_path: Path, players: list[str]) -> dict[str, int]:
        scores: dict[str, int] | None = None
        for line in log_path.read_text(encoding="utf-8").splitlines():
            match = _FINAL_SCORES_PATTERN.match(line)
            if match is None:
                continue
            scores = {}
            for entry in match.group("scores").split(","):
                player, separator, score = entry.strip().rpartition("=")
                if not separator or not player.strip():
                    raise ValueError(f"Invalid final score line in {log_path}: {line}")
                scores[player.strip()] = int(score.strip())
        if scores is None:
            raise ValueError(f"Final scores are missing in {log_path}")
        if set(scores) != set(players):
            raise ValueError(f"Final scores do not match Players in {log_path}")
        return scores

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def _merge_player_outcome_stats(
        totals: PlayerOutcomeStats,
        game_stats: PlayerOutcomeStats,
        *,
        is_first_player: bool,
    ) -> None:
        if is_first_player:
            totals.first_player_count += 1
        else:
            totals.second_player_count += 1
        totals.total_food += game_stats.total_food
        totals.plant_food += game_stats.plant_food
        totals.meat_food += game_stats.meat_food
        totals.bamboo_food += game_stats.bamboo_food
        # SPRING
        totals.eggs_eaten += game_stats.eggs_eaten
        totals.elephant_graveyard_food += game_stats.elephant_graveyard_food
        totals.total_population_given += game_stats.total_population_given
        totals.total_population_lost += game_stats.total_population_lost
        totals.starved_population += game_stats.starved_population
        totals.hunted_population += game_stats.hunted_population
        totals.total_species += game_stats.total_species
        totals.extinct_species += game_stats.extinct_species
        totals.trait_round_copies.update(game_stats.trait_round_copies)

    def _parse_player_outcome_round(
        self,
        log_path: Path,
        round_number: int,
        round_sections: dict[str, list[str]],
        totals: dict[str, PlayerOutcomeStats],
        species_owners: dict[str, str],
        seen_species: set[str],
        previous_survivors: dict[str, int],
    ) -> tuple[dict[str, int], set[str]]:
        if "ADAPTATION" not in round_sections or "FEEDING" not in round_sections:
            raise ValueError(
                f"Incomplete adaptation or feeding data in {log_path} "
                f"for round {round_number}"
            )

        starting_species = self._read_player_species_states(
            round_sections["ADAPTATION"]
        )
        if not starting_species:
            raise ValueError(
                f"Missing post-adaptation species board in {log_path}, "
                f"round {round_number}"
            )
        surviving_species = self._read_species_states(round_sections["FEEDING"])
        starved_population, hunted_population = (
            self._read_population_loss_causes(round_sections["FEEDING"])
        )
        traits_by_species = self._record_player_outcome_species(
            starting_species,
            totals,
            species_owners,
            seen_species,
            previous_survivors,
        )
        food_by_species = self._read_food_totals(
            round_sections["FEEDING"],
            round_sections.get("SCORING"),
            traits_by_species,
        )
        self._record_player_outcome_food(
            food_by_species,
            totals,
            species_owners,
            log_path,
        )

        next_survivors: dict[str, int] = {}
        extinct_species: set[str] = set()
        for species_id, (_, _, starting_population) in starting_species.items():
            surviving_state = surviving_species.get(species_id)
            surviving_population = surviving_state[1] if surviving_state is not None else 0
            stats = totals[species_owners[species_id]]
            stats.total_population_lost += max(
                0,
                starting_population - surviving_population,
            )
            stats.starved_population += starved_population.get(species_id, 0)
            stats.hunted_population += hunted_population.get(species_id, 0)
            if surviving_state is None:
                extinct_species.add(species_id)
            else:
                next_survivors[species_id] = surviving_population
        return next_survivors, extinct_species

    @staticmethod
    def _record_player_outcome_species(
        starting_species: dict[str, tuple[str, tuple[str, ...], int]],
        totals: dict[str, PlayerOutcomeStats],
        species_owners: dict[str, str],
        seen_species: set[str],
        previous_survivors: dict[str, int],
    ) -> dict[str, set[str]]:
        traits_by_species: dict[str, set[str]] = {}
        for species_id, (owner, traits, population) in starting_species.items():
            if owner not in totals:
                raise ValueError(f"Unknown species owner {owner!r}")
            species_owners[species_id] = owner
            stats = totals[owner]
            if species_id not in seen_species:
                seen_species.add(species_id)
                stats.total_species += 1
                stats.total_population_given += population
            else:
                stats.total_population_given += max(
                    0,
                    population - previous_survivors.get(species_id, 0),
                )
            stats.trait_round_copies.update(traits)
            traits_by_species[species_id] = set(traits)
        return traits_by_species

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def _record_player_outcome_food(
        food_by_species: dict[str, _FoodTotals],
        totals: dict[str, PlayerOutcomeStats],
        species_owners: dict[str, str],
        log_path: Path,
    ) -> None:
        for species_id, food in food_by_species.items():
            owner = species_owners.get(species_id)
            if owner is None:
                raise ValueError(f"Unknown species {species_id} in {log_path}")
            stats = totals[owner]
            stats.total_food += food.total
            stats.plant_food += food.plant
            stats.meat_food += food.meat
            stats.bamboo_food += food.bamboo
            # SPRING
            stats.eggs_eaten += food.egg
            stats.elephant_graveyard_food += food.elephant_graveyard

    @staticmethod
    def _parse_log(
        log_path: Path,
        totals: defaultdict[str, TraitAssignmentCounts],
    ) -> None:
        players, winner, assignment_lines = TraitAssignmentParser._read_log(log_path)
        if len(players) != 2 or len(set(players)) != 2 or not all(players):
            raise ValueError(f"Expected two player names in {log_path}")
        if winner != "None" and winner not in players:
            raise ValueError(f"Winner is missing or does not match Players in {log_path}")

        loser = next((player for player in players if player != winner), None)
        for line_number, player, trait in assignment_lines:
            if player not in players:
                raise ValueError(
                    f"Unknown assigning player {player!r} on " f"{log_path}:{line_number}"
                )
            if winner == "None":
                totals[trait].tied += 1
            elif player == winner:
                totals[trait].winner += 1
            elif player == loser:
                totals[trait].loser += 1

    @staticmethod
    def _read_log(
        log_path: Path,
    ) -> tuple[list[str], str, list[tuple[int, str, str]]]:
        players: list[str] | None = None
        winner: str | None = None
        assignment_lines: list[tuple[int, str, str]] = []
        reading_initial_preparation = False
        initial_preparation_read = False
        current_player: str | None = None

        for line_number, line in enumerate(
            log_path.read_text(encoding="utf-8").splitlines(),
            start=1,
        ):
            round_match = _ROUND_PATTERN.match(line)
            if round_match is not None:
                reading_initial_preparation = (
                    not initial_preparation_read
                    and round_match.group("round") == "1"
                    and round_match.group("phase") == "PREPARATION"
                )
                if reading_initial_preparation:
                    initial_preparation_read = True
                current_player = None

            if line.startswith("Players: "):
                players = [name.strip() for name in line.removeprefix("Players: ").split(",")]
            elif line.startswith("Winner: "):
                winner = line.removeprefix("Winner: ").strip()

            if reading_initial_preparation:
                player_match = re.match(r"^\s*(?P<player>[^:]+) hand:", line)
                if player_match is not None:
                    current_player = player_match.group("player").strip()
                else:
                    species_match = _SPECIES_BOARD_PATTERN.match(line)
                    if species_match is not None and current_player is not None:
                        assignment_lines.extend(
                            (line_number, current_player, trait.strip())
                            for trait in species_match.group("traits").split(",")
                            if trait.strip() and trait.strip().lower() != "none"
                        )

            match = _ASSIGNMENT_PATTERN.match(line)
            if match is not None:
                assignment_lines.append(
                    (
                        line_number,
                        match.group("player").strip(),
                        match.group("trait"),
                    )
                )

        if players is None:
            raise ValueError(f"Expected two player names in {log_path}")
        if winner is None:
            raise ValueError(f"Winner is missing or does not match Players in {log_path}")
        return players, winner, assignment_lines

    @staticmethod
    def _read_player_species_states(
        lines: list[str],
    ) -> dict[str, tuple[str, tuple[str, ...], int]]:
        states: dict[str, tuple[str, tuple[str, ...], int]] = {}
        current_player: str | None = None
        for line in lines:
            player_match = _PLAYER_HAND_PATTERN.match(line)
            if player_match is not None:
                current_player = player_match.group("player").strip()
                continue

            species_match = _SPECIES_BOARD_PATTERN.match(line)
            if species_match is None or current_player is None:
                continue
            traits = tuple(
                trait.strip()
                for trait in species_match.group("traits").split(",")
                if trait.strip() and trait.strip().lower() != "none"
            )
            states[species_match.group("species")] = (
                current_player,
                traits,
                int(species_match.group("population")),
            )
        return states

    # ELEPHANT_GRAVEYARD
    def _parse_food_log(
        self,
        log_path: Path,
        totals: defaultdict[str, defaultdict[int, TraitRoundFoodStats]],
    ) -> set[int]:
        sections = self._read_round_sections(log_path)
        round_numbers = set(sections)
        if any(
            "ADAPTATION" not in round_sections or "FEEDING" not in round_sections
            for round_sections in sections.values()
        ):
            raise ValueError(f"Incomplete adaptation or feeding data in {log_path}")

        for round_number, round_sections in sections.items():
            traits_by_species = TraitAssignmentParser._read_adaptation_traits(
                round_sections["ADAPTATION"]
            )
            food_by_species = TraitAssignmentParser._read_food_totals(
                round_sections["FEEDING"],
                round_sections.get("SCORING"),
                traits_by_species,
            )
            for species_id, trait_names in traits_by_species.items():
                for trait in trait_names:
                    stats = totals[trait][round_number]
                    stats.species_count += 1
                    species_food = food_by_species[species_id]
                    stats.total_food += species_food.total
                    stats.total_plant_food += species_food.plant
                    stats.total_meat_food += species_food.meat
                    stats.total_bamboo_food += species_food.bamboo
                    # SPRING
                    stats.eggs_eaten += species_food.egg
                    stats.total_elephant_graveyard_food += (
                        species_food.elephant_graveyard
                    )

        if not round_numbers:
            raise ValueError(f"No round data found in {log_path}")
        return round_numbers

    # ELEPHANT_GRAVEYARD
    def _read_round_sections(self, log_path: Path) -> dict[int, dict[str, list[str]]]:
        lines = log_path.read_text(encoding="utf-8").splitlines()
        if any(
            line.startswith("Minimodules:")
            and "Elephant Graveyard" in line.removeprefix("Minimodules:")
            for line in lines
        ):
            self.includes_elephant_graveyard = True
        if any(
            line.startswith("Modules:")
            and BAMBOO_GROVE in line.removeprefix("Modules:").strip().split(", ")
            for line in lines
        ):
            self.includes_bamboo_grove = True
        # SPRING
        if any(
            line.startswith("Minimodules:")
            and "spring"
            in {
                minimodule.strip().casefold()
                for minimodule in line.removeprefix("Minimodules:").split(",")
            }
            for line in lines
        ):
            self.includes_spring = True
        sections: defaultdict[int, dict[str, list[str]]] = defaultdict(dict)
        current_round: int | None = None
        phase: str | None = None
        for line in lines:
            round_match = _ROUND_PATTERN.match(line)
            if round_match is not None:
                current_round = int(round_match.group("round"))
                phase = round_match.group("phase")
            elif current_round is not None and phase is not None:
                sections[current_round].setdefault(phase, []).append(line)
        return dict(sections)

    @staticmethod
    def _read_adaptation_traits(lines: list[str]) -> dict[str, set[str]]:
        traits_by_species: dict[str, set[str]] = {}
        reading_board = False
        for line in lines:
            if line == "Species at the end of adaptation:":
                reading_board = True
                continue
            if not reading_board:
                continue

            match = _SPECIES_BOARD_PATTERN.match(line)
            if match is not None:
                traits_by_species[match.group("species")] = {
                    trait.strip()
                    for trait in match.group("traits").split(",")
                    if trait.strip() and trait.strip().lower() != "none"
                }
        return traits_by_species

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def _read_food_totals(
        feeding_lines: list[str],
        scoring_lines: list[str] | None = None,
        traits_by_species: dict[str, set[str]] | None = None,
    ) -> defaultdict[str, _FoodTotals]:
        food_by_species: defaultdict[str, _FoodTotals] = defaultdict(_FoodTotals)
        TraitAssignmentParser._read_elephant_graveyard_food(
            feeding_lines,
            food_by_species,
        )
        # BAMBOO_GROVE
        for line in feeding_lines:
            match = _FEEDING_SUMMARY_PATTERN.match(line)
            if match is not None:
                food_totals = food_by_species[match.group("species")]
                food_totals.plant += int(match.group("plant"))
                food_totals.meat += int(match.group("meat"))
                food_totals.bamboo += int(match.group("bamboo") or 0)
                # SPRING
                food_totals.egg += int(match.group("egg") or 0)
                continue
            for match in _FOOD_EATEN_PATTERN.finditer(line):
                food_by_species[match.group("species")].add(
                    match.group("food_type"),
                    int(match.group("amount")),
                )

        exact_scores, stored_bamboo, discarded_bamboo = (
            TraitAssignmentParser._read_scoring_food_totals(scoring_lines or [])
        )
        if exact_scores:
            for species_id, species_food in food_by_species.items():
                scored_food = exact_scores.setdefault(species_id, _FoodTotals())
                scored_food.elephant_graveyard = min(
                    species_food.elephant_graveyard,
                    scored_food.meat,
                )
            return defaultdict(_FoodTotals, exact_scores)
        TraitAssignmentParser._apply_scoring_fallback(
            food_by_species,
            stored_bamboo,
            discarded_bamboo,
            traits_by_species or {},
        )
        return food_by_species

    @staticmethod
    def _apply_scoring_fallback(
        food_by_species: defaultdict[str, _FoodTotals],
        stored_bamboo: dict[str, int],
        discarded_bamboo: set[str],
        traits_by_species: dict[str, set[str]],
    ) -> None:
        for species_id in discarded_bamboo:
            food_by_species[species_id].bamboo = 0
        for species_id, amount in stored_bamboo.items():
            food_by_species[species_id].bamboo += amount
        for species_id, trait_names in traits_by_species.items():
            if "Monophagous" in trait_names:
                food_by_species[species_id].plant = 0
                food_by_species[species_id].meat = 0
                food_by_species[species_id].egg = 0
        for species_food in food_by_species.values():
            species_food.elephant_graveyard = min(
                species_food.elephant_graveyard,
                species_food.meat,
            )

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def _read_elephant_graveyard_food(
        feeding_lines: list[str],
        food_by_species: defaultdict[str, _FoodTotals],
    ) -> None:
        for line in feeding_lines:
            match = _ELEPHANT_GRAVEYARD_EATEN_PATTERN.search(line)
            if match is not None:
                food_by_species[match.group("species")].elephant_graveyard += int(
                    match.group("amount")
                )

    @staticmethod
    def _read_scoring_food_totals(
        scoring_lines: list[str],
    ) -> tuple[dict[str, _FoodTotals], dict[str, int], set[str]]:
        exact_scores: dict[str, _FoodTotals] = {}
        # BAMBOO_GROVE
        stored_bamboo: dict[str, int] = {}
        discarded_bamboo: set[str] = set()
        for line in scoring_lines:
            scored_match = _SCORED_FOOD_PATTERN.match(line)
            if scored_match is not None:
                exact_scores[scored_match.group("species")] = _FoodTotals(
                    plant=int(scored_match.group("plant")),
                    meat=int(scored_match.group("meat")),
                    bamboo=int(scored_match.group("bamboo")),
                    # SPRING
                    egg=int(scored_match.group("egg") or 0),
                )
                continue

            stored_match = _STORED_BAMBOO_SCORING_PATTERN.match(line)
            if stored_match is not None:
                species_id = stored_match.group("species")
                stored_bamboo[species_id] = (
                    stored_bamboo.get(species_id, 0) + int(stored_match.group("amount"))
                )
                continue

            bamboo_match = _BAMBOO_SCORING_PATTERN.match(line)
            if bamboo_match is None:
                continue
            species_id = bamboo_match.group("species")
            if species_id in exact_scores:
                continue
            if bamboo_match.group("outcome") in ("discarded", "stored"):
                discarded_bamboo.add(species_id)
        return exact_scores, stored_bamboo, discarded_bamboo

    @staticmethod
    def _read_species_states(
        lines: list[str],
    ) -> dict[str, tuple[tuple[str, ...], int]]:
        states: dict[str, tuple[tuple[str, ...], int]] = {}
        for line in lines:
            summary_match = _FEEDING_SUMMARY_PATTERN.match(line)
            if summary_match is not None:
                population = summary_match.group("population")
                if population != "extinct":
                    states[summary_match.group("species")] = ((), int(population))
                continue

            match = _SPECIES_BOARD_PATTERN.match(line)
            if match is None:
                continue
            traits = tuple(
                sorted(
                    trait.strip()
                    for trait in match.group("traits").split(",")
                    if trait.strip() and trait.strip().lower() != "none"
                )
            )
            states[match.group("species")] = (
                traits,
                int(match.group("population")),
            )
        return states

    @staticmethod
    def _read_population_loss_causes(
        lines: list[str],
    ) -> tuple[dict[str, int], dict[str, int]]:
        starved: dict[str, int] = defaultdict(int)
        hunted: dict[str, int] = defaultdict(int)
        for line in lines:
            for match in _STARVED_PATTERN.finditer(line):
                before = int(match["before"])
                after = match["after"]
                lost = before if after == "extinct" else before - int(after)
                starved[match["species"]] += lost
            for hunt_match in _HUNT_PATTERN.finditer(line):
                for loss_match in _HUNT_LOSS_PATTERN.finditer(hunt_match["prey"]):
                    hunted[loss_match["species"]] += int(loss_match["amount"])
        return dict(starved), dict(hunted)

    # ELEPHANT_GRAVEYARD
    def _parse_combination_log(
        self,
        log_path: Path,
        totals: defaultdict[tuple[str, ...], TraitCombinationStats],
    ) -> None:
        sections = self._read_round_sections(log_path)
        if not sections:
            raise ValueError(f"No round data found in {log_path}")

        for round_number, round_sections in sections.items():
            if "ADAPTATION" not in round_sections or "FEEDING" not in round_sections:
                raise ValueError(
                    f"Incomplete adaptation or feeding data in {log_path} "
                    f"for round {round_number}"
                )
            if "Species at the end of adaptation:" not in round_sections["ADAPTATION"]:
                raise ValueError(
                    f"Missing post-adaptation species board in {log_path}, " f"round {round_number}"
                )
            if not any(
                line.startswith("Watering hole after feeding:")
                for line in round_sections["FEEDING"]
            ):
                raise ValueError(
                    f"Missing completed feeding phase in {log_path}, round {round_number}"
                )
            starting_species = TraitAssignmentParser._read_species_states(
                round_sections["ADAPTATION"]
            )
            surviving_species = TraitAssignmentParser._read_species_states(
                round_sections["FEEDING"]
            )
            starved_population, hunted_population = (
                TraitAssignmentParser._read_population_loss_causes(
                    round_sections["FEEDING"]
                )
            )
            food_by_species = TraitAssignmentParser._read_food_totals(
                round_sections["FEEDING"],
                round_sections.get("SCORING"),
                {
                    species_id: set(combination)
                    for species_id, (combination, _) in starting_species.items()
                },
            )

            for species_id, (combination, starting_population) in starting_species.items():
                surviving_state = surviving_species.get(species_id)
                surviving_population = surviving_state[1] if surviving_state is not None else 0
                stats = totals[combination]
                stats.species_rounds_present += 1
                species_food = food_by_species[species_id]
                stats.total_food += species_food.total
                stats.total_plant_food += species_food.plant
                stats.total_meat_food += species_food.meat
                stats.total_bamboo_food += species_food.bamboo
                # SPRING
                stats.eggs_eaten += species_food.egg
                stats.total_elephant_graveyard_food += (
                    species_food.elephant_graveyard
                )
                stats.total_population_at_start_of_feeding += starting_population
                stats.total_lost_population += max(
                    0,
                    starting_population - surviving_population,
                )
                stats.starved_population += starved_population.get(species_id, 0)
                stats.hunted_population += hunted_population.get(species_id, 0)
                if surviving_state is None:
                    stats.times_extinct += 1

    @staticmethod
    def _read_solo_species_states(
        lines: list[str],
    ) -> dict[str, tuple[str, int]]:
        states: dict[str, tuple[str, int]] = {}
        for line in lines:
            summary_match = _FEEDING_SUMMARY_PATTERN.match(line)
            if summary_match is not None:
                population = summary_match.group("population")
                if population != "extinct":
                    states[summary_match.group("species")] = (
                        summary_match.group("solo_species"),
                        int(population),
                    )
                continue

            match = _SOLO_SPECIES_BOARD_PATTERN.match(line)
            if match is not None:
                states[match.group("species")] = (
                    match.group("solo_species"),
                    int(match.group("population")),
                )
        return states

    # ELEPHANT_GRAVEYARD
    def _parse_solo_species_log(
        self,
        log_path: Path,
        totals: defaultdict[str, SoloSpeciesStats],
    ) -> None:
        sections = self._read_round_sections(log_path)
        if not sections:
            raise ValueError(f"No round data found in {log_path}")

        for round_number, round_sections in sections.items():
            if "ADAPTATION" not in round_sections or "FEEDING" not in round_sections:
                raise ValueError(
                    f"Incomplete adaptation or feeding data in {log_path} "
                    f"for round {round_number}"
                )
            if "Species at the end of adaptation:" not in round_sections["ADAPTATION"]:
                raise ValueError(
                    f"Missing post-adaptation species board in {log_path}, " f"round {round_number}"
                )
            if not any(
                line.startswith("Watering hole after feeding:")
                for line in round_sections["FEEDING"]
            ):
                raise ValueError(
                    f"Missing completed feeding phase in {log_path}, round {round_number}"
                )

            starting_species = TraitAssignmentParser._read_solo_species_states(
                round_sections["ADAPTATION"]
            )
            surviving_species = TraitAssignmentParser._read_solo_species_states(
                round_sections["FEEDING"]
            )
            starved_population, hunted_population = (
                TraitAssignmentParser._read_population_loss_causes(
                    round_sections["FEEDING"]
                )
            )
            traits_by_species = TraitAssignmentParser._read_adaptation_traits(
                round_sections["ADAPTATION"]
            )
            food_by_species = TraitAssignmentParser._read_food_totals(
                round_sections["FEEDING"],
                round_sections.get("SCORING"),
                traits_by_species,
            )

            for species_id, (solo_species, starting_population) in starting_species.items():
                surviving_state = surviving_species.get(species_id)
                surviving_population = surviving_state[1] if surviving_state else 0
                stats = totals[solo_species]
                stats.species_rounds_present += 1
                species_food = food_by_species[species_id]
                stats.total_food += species_food.total
                stats.total_plant_food += species_food.plant
                stats.total_meat_food += species_food.meat
                stats.total_bamboo_food += species_food.bamboo
                # SPRING
                stats.eggs_eaten += species_food.egg
                stats.total_elephant_graveyard_food += (
                    species_food.elephant_graveyard
                )
                stats.total_population_at_start_of_feeding += starting_population
                stats.total_lost_population += max(
                    0,
                    starting_population - surviving_population,
                )
                stats.starved_population += starved_population.get(species_id, 0)
                stats.hunted_population += hunted_population.get(species_id, 0)
                if surviving_state is None:
                    stats.times_extinct += 1
