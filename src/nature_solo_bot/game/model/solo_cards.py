from nature_solo_bot.game.model.trait_cards import (
    ARBOREAL,
    CAMOUFLAGED,
    FLOCKING,
    FOLIVORE,
    GOOD_EYESIGHT,
    MONOPHAGOUS,
    NESTING,
    OPPORTUNISTIC,
    ROOT_EATING,
    SEED_DISPERSAL,
    SOCIAL,
    STALKING,
)

from .solo_species import SoloEffect, SoloSpecies
from .symbol import Symbol, SymbolIncrease, SymbolName

# ----- Nature Solo Species -----
EVADER = SoloSpecies(
    name="Evader",
    pink_symbols=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION, make_hunter=True),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.LEAF, make_hunter=True),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION, make_hunter=True),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE, make_hunter=True),
    ],
)
GLUTTON = SoloSpecies(
    name="Glutton",
    pink_symbols=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.SIZE),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT),
        Symbol(SymbolName.ARMADILLO, make_hunter=True),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION, make_hunter=True),
    ],
)
PROPAGATOR = SoloSpecies(
    name="Propagator",
    effect_id=SoloEffect.PROPAGATOR,
    pink_symbols=[
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.LEAF),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.VULTURE, make_hunter=True),
        Symbol(SymbolName.SEEDLING),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, make_hunter=True),
    ],
)
PREDATOR = SoloSpecies(
    name="Predator",
    effect_id=SoloEffect.PREDATOR,
    pink_symbols=[
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION, make_hunter=True),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.CAT),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.GEAR),
    ],
    blue_symbols=[
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION, make_hunter=True),
        Symbol(SymbolName.GEAR, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
    ],
)
SCAMP = SoloSpecies(
    name="Scamp",
    pink_symbols=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.LEAF),
    ],
    blue_symbols=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR, make_hunter=True),
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, make_hunter=True),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.LEAF),
    ],
)
SCAVENGER = SoloSpecies(
    name="Scavenger",
    pink_symbols=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.SIZE, make_hunter=True),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.CAT),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING, make_hunter=True),
    ],
)
NATURE_SOLO_CARDS = [
    EVADER,
    GLUTTON,
    PREDATOR,
    PROPAGATOR,
    SCAMP,
    SCAVENGER,
]
# FLIGHT
# ----- Flight Solo Species -----
CROW = SoloSpecies(
    name="Crow",
    add_trait=[OPPORTUNISTIC, SOCIAL],
    effect_id=SoloEffect.CROW,
    pink_symbols=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE, make_hunter=True),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.VULTURE, make_hunter=True),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
    ],
)
FINCH = SoloSpecies(
    name="Finch",
    add_trait=[FLOCKING, SEED_DISPERSAL],
    effect_id=SoloEffect.FINCH,
    pink_symbols=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.POPULATION),
    ],
)
HAWK = SoloSpecies(
    name="Hawk",
    add_trait=[CAMOUFLAGED, GOOD_EYESIGHT],
    effect_id=SoloEffect.HAWK,
    pink_symbols=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE, make_hunter=True),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols=[
        Symbol(SymbolName.GEAR, make_hunter=True),
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
    ],
)
HERON = SoloSpecies(
    name="Heron",
    add_trait=[NESTING, CAMOUFLAGED],
    effect_id=SoloEffect.HERON,
    pink_symbols=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE, make_hunter=True),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR, make_hunter=True),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
    ],
)
FLIGHT_SOLO_CARDS = [
    CROW,
    FINCH,
    HAWK,
    HERON,
]
# BAMBOO_GROVE
# ----- Bamboo Grove Solo Species -----
CHI_CHI = SoloSpecies(
    name="Chi Chi",
    add_trait=[MONOPHAGOUS],
    effect_id=SoloEffect.CHI_CHI,
    pink_symbols=[
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.LEAF),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols=[
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
    ],
)
CHOMPS = SoloSpecies(
    name="Chomps",
    add_trait=[ROOT_EATING, SOCIAL],
    effect_id=SoloEffect.CHOMPS,
    pink_symbols=[
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.GEAR),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.POPULATION),
    ],
    blue_symbols=[
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, make_hunter=True),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.CAT, make_hunter=True),
    ],
)
FENG = SoloSpecies(
    name="Feng",
    add_trait=[OPPORTUNISTIC, FOLIVORE],
    effect_id=SoloEffect.FENG,
    pink_symbols=[
        Symbol(SymbolName.LEAF),
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.SEEDLING, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO),
    ],
    blue_symbols=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.ARMADILLO),
        Symbol(SymbolName.LEAF),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.LEAF, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.GEAR),
    ],
)
TRIM = SoloSpecies(
    name="Trim",
    add_trait=[STALKING, ARBOREAL],
    effect_id=SoloEffect.TRIM,
    pink_symbols=[
        Symbol(SymbolName.GEAR),
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE),
        Symbol(SymbolName.ARMADILLO, increase=SymbolIncrease.SIZE),
    ],
    pink_symbols_last_round=[
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.SIZE),
    ],
    blue_symbols=[
        Symbol(SymbolName.CAT, make_hunter=True),
        Symbol(SymbolName.GEAR, increase=SymbolIncrease.SIZE),
        Symbol(SymbolName.VULTURE, increase=SymbolIncrease.POPULATION),
        Symbol(SymbolName.SEEDLING),
    ],
    blue_symbols_last_round=[
        Symbol(SymbolName.CAT, increase=SymbolIncrease.POPULATION, make_hunter=True),
        Symbol(SymbolName.GEAR),
    ],
)
BAMBOO_GROVE_SOLO_CARDS = [
    CHI_CHI,
    CHOMPS,
    FENG,
    TRIM,
]
