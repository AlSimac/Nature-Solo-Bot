from enum import Enum

from nature_solo_bot.game.model.trait import Trait

from .symbol import Symbol


class SoloEffect(str, Enum):
    PREDATOR = "predator"
    PROPAGATOR = "propagator"
    # FLIGHT
    CROW = "crow"
    FINCH = "finch"
    HAWK = "hawk"
    HERON = "heron"
    # BAMBOO_GROVE
    CHI_CHI = "chi chi"
    CHOMPS = "chomps"
    FENG = "feng"
    TRIM = "trim"


class SoloSpecies:
    """A Solo species card."""

    def __init__(
        self,
        name: str = "Solo Species",
        add_trait: list[Trait] | None = None,
        effect_id: str | None = None,
        pink_symbols: list[Symbol] | None = None,
        pink_symbols_last_round: list[Symbol] | None = None,
        blue_symbols: list[Symbol] | None = None,
        blue_symbols_last_round: list[Symbol] | None = None,
    ):
        """Initialize a solo species with a name and traits."""
        self.name = name
        self.add_trait = add_trait
        self.effect_id = effect_id
        self.pink_symbols = pink_symbols or []
        self.pink_symbols_last_round = pink_symbols_last_round or []
        self.blue_symbols = blue_symbols or []
        self.blue_symbols_last_round = blue_symbols_last_round or []
