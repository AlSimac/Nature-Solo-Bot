"""Game state snapshot for the Nature-like solo board game."""

from dataclasses import dataclass, field
from enum import Enum

from nature_solo_bot.const import BAMBOO, BAMBOO_GROVE, EGG, ELEPHANT_GRAVEYARD, NATURE, PLANT

from .card import Card
from .minimodules import Minimodules
from .player import Player


class GamePhase(Enum):
    PREPARATION = "preparation"
    ADAPTATION = "adaptation"
    FEEDING = "feeding"
    SCORING = "scoring"


class Difficulty(Enum):
    """Starting-game settings controlled by the selected difficulty."""

    EASIEST = (1, 5, 2)
    EASY = (2, 6, 3)
    MEDIUM = (3, 7, 4)
    HARD = (4, 8, 5)
    HARDEST = (5, 9, 6)

    def __init__(
        self, round_one_population: int, cards_to_draw: int, cards_to_draw_modules: int
    ) -> None:
        self.round_one_population = round_one_population
        self.cards_to_draw = cards_to_draw
        self.cards_to_draw_modules = cards_to_draw_modules


@dataclass
class ModuleDeck:
    """Draw and discard piles belonging to one game module."""

    deck: list[Card] = field(default_factory=list)
    discard: list[Card] = field(default_factory=list)


class GameState:
    """Stores a complete snapshot of a game at any moment in time."""

    def __init__(
        self,
        difficulty: Difficulty = Difficulty.MEDIUM,
        modules: list[str] | None = None,
        minimodules: list[str] | None = None,
    ) -> None:
        """Initialize a fresh game state."""
        # global settings
        self.seed: None = None
        self.max_traits = 3
        self.max_size = 4
        self.difficulty = difficulty
        # rounds and phases
        self.current_round: int = 0
        self.total_rounds: int = 4
        self.current_phase: GamePhase = GamePhase.PREPARATION
        # players
        self.number_players: int = 2
        self.players: list[Player] = []
        self.active_player_index: int = 0
        # decks
        self.nature_deck: list[Card] = []
        self.nature_discard: list[Card] | None = []
        self.modules = list(modules or [])
        self.module_decks: dict[str, ModuleDeck] = {}
        # watering hole
        self.food_card: Card | None = None
        self.plant_per_round: int = 0
        # SPRING, BAMBOO_GROVE
        self.watering_hole_food: dict[str, int] = {
            PLANT: 0,
            EGG: {player: 0 for player in self.players},
            BAMBOO: 0,
        }
        # Mini modules
        self.minimodules = [
            Minimodules.normalize(minimodule) for minimodule in minimodules or []
        ]

        # ELEPHANT_GRAVEYARD
        if ELEPHANT_GRAVEYARD in self.minimodules:
            self.elephant_graveyard_meat = 0

        for module in self.modules:
            # BAMBOO_GROVE
            if module == BAMBOO_GROVE:
                self.module_decks[module] = ModuleDeck()
                self.bamboo_grove_deck = self.module_decks[module].deck
                self.bamboo_grove_discard = self.module_decks[module].discard
                self.bamboo_per_round: int = 0

            else:
                raise ValueError(f"Unsupported game module: {module}")

        self.all_decks: list[list[Card]] = [
            self.nature_deck,
            *(module_deck.deck for module_deck in self.module_decks.values()),
        ]
        # endgame
        self.game_over: bool = False
        self.winner: None = None

    @property
    def total_watering_hole_food(self) -> int:
        non_egg_food = sum(
            amount for food_type, amount in self.watering_hole_food.items() if food_type != EGG
        )
        return non_egg_food + sum(self.watering_hole_egg.values())

    @property
    def watering_hole_plant(self) -> int:
        return self.watering_hole_food[PLANT]

    @watering_hole_plant.setter
    def watering_hole_plant(self, amount: int) -> None:
        self.watering_hole_food[PLANT] = amount

    # SPRING
    @property
    def watering_hole_egg(self) -> dict[Player, int]:
        return self.watering_hole_food[EGG]

    @watering_hole_egg.setter
    def watering_hole_egg(self, amount: dict[Player, int]) -> None:
        self.watering_hole_food[EGG] = amount

    def get_opponent(self, player: Player) -> Player | None:
        """Return the other player object, or None if no opponent is available."""
        return next(
            (candidate for candidate in self.players if candidate is not player),
            None,
        )

    # BAMBOO_GROVE
    @property
    def watering_hole_bamboo(self) -> int:
        return self.watering_hole_food[BAMBOO]

    @watering_hole_bamboo.setter
    def watering_hole_bamboo(self, amount: int) -> None:
        self.watering_hole_food[BAMBOO] = amount

    def trait_discard_pile(self, card: Card) -> list[Card]:
        """Return the discard pile belonging to a trait card's deck."""
        if card.deck == NATURE:
            if self.nature_discard is None:
                raise RuntimeError("The Nature discard pile is not initialized.")

            return self.nature_discard

        try:
            return self.module_decks[card.deck].discard

        except KeyError as error:
            raise ValueError(
                f"No discard pile is configured for trait deck {card.deck!r}."
            ) from error
