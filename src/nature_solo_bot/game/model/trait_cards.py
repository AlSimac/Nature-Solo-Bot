from .trait import Trait

# Hunter trait
HUNTER = Trait(
    name="Hunter",
    effect_id="hunter",
    hidden_hunter=True,
)
# ----- Nature Traits -----
CLAWED = Trait(
    name="Clawed",
    effect_id="clawed",
    attack_modifier=2,
    defense_modifier=1,
)
FAST = Trait(
    name="Fast",
    effect_id="fast",
    is_evasive=True,
)
HORNED = Trait(
    name="Horned",
    effect_id="horned",
)
OPPORTUNISTIC = Trait(
    name="Opportunistic",
    effect_id="opportunistic",
    defense_modifier=1,
)
PLATED = Trait(
    name="Plated",
    effect_id="plated",
    defense_modifier=4,
)
SCAVENGING = Trait(
    name="Scavenging",
    effect_id="scavenging",
)
SOCIAL = Trait(
    name="Social",
    effect_id="social",
)
TUSKED = Trait(
    name="Tusked",
    effect_id="tusked",
    defense_modifier=2,
)
# Promo trait
AVID_FORAGER = Trait(
    name="Avid Forager",
    effect_id="avid_forager",
)
NATURE_TRAITS = [CLAWED, FAST, HORNED, OPPORTUNISTIC, PLATED, SCAVENGING, SOCIAL, TUSKED]
# ----- Flight Traits -----
# FLIGHT
CAMOUFLAGED = Trait(
    name="Camouflaged",
    effect_id="camouflaged",
    attack_modifier=1,
    is_evasive=True,
)
FLOCKING = Trait(
    name="Flocking",
    effect_id="flocking",
    defense_modifier=0,
)
GOOD_EYESIGHT = Trait(
    name="Good Eyesight",
    effect_id="good_eyesight",
    defense_modifier=2,
)
NESTING = Trait(
    name="Nesting",
    effect_id="nesting",
    defense_modifier=1,
)
SEED_DISPERSAL = Trait(
    name="Seed Dispersal",
    effect_id="seed_dispersal",
)
# Promo traits
BROOD_PARASITE = Trait(
    name="Brood Parasite",
    effect_id="brood_parasite",
)
FLIGHT_TRAITS = [CAMOUFLAGED, FLOCKING, GOOD_EYESIGHT, NESTING, SEED_DISPERSAL]
# ----- Bamboo Grove Traits -----
# BAMBOO_GROVE
ARBOREAL = Trait(
    name="Arboreal",
    effect_id="arboreal",
    attack_modifier=1,
    is_evasive=True,
)
FOLIVORE = Trait(
    name="Folivore",
    effect_id="folivore",
    defense_modifier=1,
)
MONOPHAGOUS = Trait(
    name="Monophagous",
    effect_id="monophagous",
)
ROOT_EATING = Trait(
    name="Root Eating",
    effect_id="root_eating",
    defense_modifier=1,
)
STALKING = Trait(
    name="Stalking",
    effect_id="stalking",
    hidden_hunter=True,
)
# Promo traits
LONG_DIGESTION = Trait(
    name="Long Digestion",
    effect_id="long_digestion",
)
TERRITORIAL = Trait(
    name="Territorial",
    effect_id="territorial",
)
BAMBOO_GROVE_TRAITS = [ARBOREAL, FOLIVORE, MONOPHAGOUS, ROOT_EATING, STALKING]
