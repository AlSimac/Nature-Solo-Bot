"""Aggregate module-specific data across completed game logs."""

import re
from dataclasses import dataclass
from pathlib import Path

_ELEPHANT_GRAVEYARD = "elephant graveyard"
_ELEPHANT_GRAVEYARD_STOCK = re.compile(
    r"^Elephant Graveyard(?: .+)?: (?P<amount>\d+) meat$"
)
_ELEPHANT_GRAVEYARD_EATEN = re.compile(
    r"\bate (?P<amount>\d+) meat food \(Elephant Graveyard\)"
)
_BAMBOO_GROVE = "bamboo grove"
_BAMBOO_ROUND = re.compile(r"^ROUND (?P<round>\d+) - (?P<phase>FEEDING|SCORING)$")
_BAMBOO_FEEDING_FOOD = re.compile(
    r"^\s+(?P<species>S\d+) .+food \(plant/meat/bamboo(?:/egg)?\)="
    r"(?P<plant>\d+)/(?P<meat>\d+)/(?P<bamboo>\d+)(?:/\d+)?\)"
    r"(?:; fed=\d+/\d+)?$"
)
_BAMBOO_SCORED_FOOD = re.compile(
    r"^\s+(?P<species>S\d+) scored food: "
    r"(?P<plant>\d+) plant, (?P<meat>\d+) meat, (?P<bamboo>\d+) bamboo"
)
_BAMBOO_DISCARDED = re.compile(
    r"^\s+S\d+ bamboo food: (?P<amount>\d+) discarded$"
)
_SPRING = "spring"
_SPRING_WATERING_HOLE = re.compile(
    r"^Watering hole (?P<timing>before|after) feeding: "
    r".*; Spring eggs: (?P<eggs>.+)$"
)
_SPRING_TURN = re.compile(r"^\s+(?P<player>[^:]+) turn: (?P<actions>.*)$")
_SPRING_EGG_STOCK = re.compile(r"^(?P<player>[^=,]+)=(?P<amount>\d+)$")
_SPRING_EGG_DISCARDED = re.compile(r"\(discarded a Spring egg\)")
_SPRING_CARD_DISCARDED = re.compile(
    r"\bdiscarded (?!a Spring egg).+? \(\+\d+ (?:plant|meat|bamboo); [^)]+\)"
)
_SPRING_EATEN = re.compile(
    r"\bS\d+ ate (?P<amount>\d+) egg food \(Spring\)"
)


@dataclass(slots=True)
class ModuleDataStats:
    """Total value and number of games containing a module-specific metric."""

    total: int = 0
    games: int = 0

    @property
    def average_per_game(self) -> float:
        """Return the average among games that include this metric."""
        return self.total / self.games


class ModuleDataParser:
    """Read module-specific metrics from game logs."""

    def parse_folder(self, folder: str | Path) -> dict[str, ModuleDataStats]:
        """Aggregate module data from every game log under ``folder``."""
        directory = Path(folder)
        if not directory.is_dir():
            raise ValueError(f"Log folder does not exist or is not a directory: {directory}")

        log_paths = sorted(directory.rglob("gamelog_*.log"))
        if not log_paths:
            raise ValueError(f"No game log files found under: {directory}")

        totals: dict[str, ModuleDataStats] = {}
        for log_path in log_paths:
            self._parse_log(log_path, totals)

        return totals

    @staticmethod
    def _parse_log(log_path: Path, totals: dict[str, ModuleDataStats]) -> None:
        lines = log_path.read_text(encoding="utf-8").splitlines()
        minimodules = {
            value.strip().casefold().replace("_", " ")
            for line in lines
            if line.startswith("Minimodules:")
            for value in line.removeprefix("Minimodules:").split(",")
        }
        modules = {
            value.strip().casefold().replace("_", " ")
            for line in lines
            if line.startswith("Modules:")
            for value in line.removeprefix("Modules:").split(",")
        }
        if _ELEPHANT_GRAVEYARD in minimodules:
            ModuleDataParser._parse_elephant_graveyard(log_path, lines, totals)

        if _SPRING in minimodules:
            ModuleDataParser._parse_spring(log_path, lines, totals)

        if _BAMBOO_GROVE in modules:
            ModuleDataParser._parse_bamboo_grove(log_path, lines, totals)

    @staticmethod
    def _parse_bamboo_grove(
        log_path: Path,
        lines: list[str],
        totals: dict[str, ModuleDataStats],
    ) -> None:
        bamboo_discarded, other_food_discarded = (
            ModuleDataParser._read_bamboo_grove_data(log_path, lines)
        )

        for metric, amount in (
            ("Bamboo eaten but discarded at scoring", bamboo_discarded),
            ("Other food eaten but discarded at scoring", other_food_discarded),
        ):
            stats = totals.setdefault(metric, ModuleDataStats())
            stats.total += amount
            stats.games += 1

    @staticmethod
    def _read_bamboo_grove_data(log_path: Path, lines: list[str]) -> tuple[int, int]:
        feeding_food, scored_food, bamboo_discarded = (
            ModuleDataParser._collect_bamboo_grove_data(lines)
        )

        other_food_discarded = 0
        for key, (scored_plant, scored_meat) in scored_food.items():
            try:
                eaten_plant, eaten_meat = feeding_food[key]
            except KeyError as error:
                raise ValueError(
                    f"Missing Bamboo Grove feeding food for {key[1]} in {log_path}"
                ) from error

            if scored_plant > eaten_plant or scored_meat > eaten_meat:
                raise ValueError(f"Invalid Bamboo Grove scored food in {log_path}")
            other_food_discarded += (
                eaten_plant - scored_plant + eaten_meat - scored_meat
            )

        return bamboo_discarded, other_food_discarded

    @staticmethod
    def _collect_bamboo_grove_data(
        lines: list[str],
    ) -> tuple[dict[tuple[int, str], tuple[int, int]], dict[tuple[int, str], tuple[int, int]], int]:
        round_number = None
        phase = None
        feeding_food: dict[tuple[int, str], tuple[int, int]] = {}
        scored_food: dict[tuple[int, str], tuple[int, int]] = {}
        bamboo_discarded = 0

        for line in lines:
            round_match = _BAMBOO_ROUND.fullmatch(line)
            if round_match is not None:
                round_number = int(round_match["round"])
                phase = round_match["phase"]
                continue

            if phase == "FEEDING" and round_number is not None:
                food_match = _BAMBOO_FEEDING_FOOD.fullmatch(line)
                if food_match is not None:
                    feeding_food[(round_number, food_match["species"])] = (
                        int(food_match["plant"]),
                        int(food_match["meat"]),
                    )
            elif phase == "SCORING" and round_number is not None:
                discarded_match = _BAMBOO_DISCARDED.fullmatch(line)
                if discarded_match is not None:
                    bamboo_discarded += int(discarded_match["amount"])

                scored_match = _BAMBOO_SCORED_FOOD.fullmatch(line)
                if scored_match is not None:
                    scored_food[(round_number, scored_match["species"])] = (
                        int(scored_match["plant"]),
                        int(scored_match["meat"]),
                    )

        return feeding_food, scored_food, bamboo_discarded

    @staticmethod
    def _parse_elephant_graveyard(
        log_path: Path,
        lines: list[str],
        totals: dict[str, ModuleDataStats],
    ) -> None:
        stock_values = [
            int(match["amount"])
            for line in lines
            if (match := _ELEPHANT_GRAVEYARD_STOCK.fullmatch(line)) is not None
        ]
        if not stock_values:
            raise ValueError(f"Missing Elephant Graveyard reserve data in {log_path}")

        meat_eaten = sum(
            int(match["amount"])
            for line in lines
            for match in _ELEPHANT_GRAVEYARD_EATEN.finditer(line)
        )
        meat_added = meat_eaten + stock_values[-1] - stock_values[0]
        if meat_added < 0:
            raise ValueError(f"Invalid Elephant Graveyard reserve data in {log_path}")

        for metric, amount in (
            ("Meat added in the graveyard", meat_added),
            ("Meat eaten from the graveyard", meat_eaten),
        ):
            stats = totals.setdefault(metric, ModuleDataStats())
            stats.total += amount
            stats.games += 1

    @staticmethod
    def _parse_spring(
        log_path: Path,
        lines: list[str],
        totals: dict[str, ModuleDataStats],
    ) -> None:
        eggs_added = 0
        eggs_discarded = 0
        opponent_eggs_eaten = 0
        own_eggs_eaten = 0
        egg_stock: dict[str, int] = {}
        feeding_rounds = 0

        for line in lines:
            watering_hole_match = _SPRING_WATERING_HOLE.fullmatch(line)
            if watering_hole_match is not None:
                logged_stock = ModuleDataParser._parse_spring_egg_stock(
                    watering_hole_match["eggs"],
                    log_path,
                )
                if watering_hole_match["timing"] == "before":
                    if egg_stock and egg_stock != logged_stock:
                        raise ValueError(
                            f"Spring egg reserve changed outside feeding in {log_path}"
                        )
                    egg_stock = logged_stock
                    feeding_rounds += 1
                elif egg_stock != logged_stock:
                    raise ValueError(
                        f"Spring egg reserve does not match feeding actions in {log_path}"
                    )
                continue

            turn_match = _SPRING_TURN.fullmatch(line)
            if turn_match is not None:
                (
                    added,
                    discarded,
                    opponent_eaten,
                    own_eaten,
                ) = ModuleDataParser._apply_spring_turn(turn_match, egg_stock, log_path)
                eggs_added += added
                eggs_discarded += discarded
                opponent_eggs_eaten += opponent_eaten
                own_eggs_eaten += own_eaten

        if feeding_rounds == 0:
            raise ValueError(f"Missing Spring feeding data in {log_path}")

        for metric, amount in (
            ("Eggs added to the WH", eggs_added),
            ("Eggs discarded", eggs_discarded),
            ("Opponent eggs eaten", opponent_eggs_eaten),
            ("Own eggs eaten", own_eggs_eaten),
        ):
            stats = totals.setdefault(metric, ModuleDataStats())
            stats.total += amount
            stats.games += 1

    @staticmethod
    def _apply_spring_turn(
        turn_match: re.Match[str],
        egg_stock: dict[str, int],
        log_path: Path,
    ) -> tuple[int, int, int, int]:
        active_player = turn_match["player"]
        if active_player not in egg_stock:
            raise ValueError(f"Missing Spring egg reserve before feeding turn in {log_path}")
        opponent_names = [name for name in egg_stock if name != active_player]
        if len(opponent_names) != 1:
            raise ValueError(f"Invalid Spring player data in {log_path}")
        opponent = opponent_names[0]

        events = []
        for pattern, event_name in (
            (_SPRING_EGG_DISCARDED, "egg_discarded"),
            (_SPRING_CARD_DISCARDED, "card_discarded"),
            (_SPRING_EATEN, "egg_eaten"),
        ):
            events.extend(
                (match.start(), event_name, match)
                for match in pattern.finditer(turn_match["actions"])
            )

        added = 0
        discarded = 0
        opponent_eaten = 0
        own_eaten = 0
        for _, event_name, match in sorted(events, key=lambda event: event[0]):
            if event_name == "card_discarded":
                added += 1
                egg_stock[active_player] += 1
            elif event_name == "egg_discarded":
                if egg_stock[active_player] == 0:
                    raise ValueError(
                        f"Spring egg discarded without an available egg in {log_path}"
                    )
                discarded += 1
                egg_stock[active_player] -= 1
            else:
                amount = int(match["amount"])
                eaten_from_opponent = min(amount, egg_stock[opponent])
                eaten_from_own = amount - eaten_from_opponent
                if eaten_from_own > egg_stock[active_player]:
                    raise ValueError(
                        f"Spring eggs eaten exceed the available supply in {log_path}"
                    )
                opponent_eaten += eaten_from_opponent
                own_eaten += eaten_from_own
                egg_stock[opponent] -= eaten_from_opponent
                egg_stock[active_player] -= eaten_from_own

        return added, discarded, opponent_eaten, own_eaten

    @staticmethod
    def _parse_spring_egg_stock(value: str, log_path: Path) -> dict[str, int]:
        stock = {}
        for entry in value.split(","):
            match = _SPRING_EGG_STOCK.fullmatch(entry.strip())
            if match is None:
                raise ValueError(f"Invalid Spring egg reserve in {log_path}: {value!r}")
            stock[match["player"]] = int(match["amount"])

        if len(stock) != 2:
            raise ValueError(f"Expected two Spring egg reserves in {log_path}")
        return stock
