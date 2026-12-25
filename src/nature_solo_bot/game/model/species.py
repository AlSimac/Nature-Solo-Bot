from enum import Enum

from nature_solo_bot.const import BAMBOO, BAMBOO_GROVE, EGG, MEAT, PLANT

from .solo_species import SoloSpecies
from .trait import Trait
from .trait_card import TraitCard
from .trait_cards import AVID_FORAGER, HUNTER, MONOPHAGOUS, STALKING


class TreeColor(Enum):
    PINK = 0
    BLUE = 1
    PINK_LAST_ROUND = 2
    BLUE_LAST_ROUND = 3


class Species:
    """Represents a species in the game."""

    def __init__(self, solo_card: SoloSpecies, round_created: int):
        """Initialize a species with a name and traits."""
        self.solo_species = solo_card
        self.trait_cards: list[TraitCard] = []
        self.round_created: int = round_created
        self.population: int = 1
        self.size: int = 1
        # SPRING, BAMBOO_GROVE
        self.eaten_food: dict[str, int] = {
            PLANT: 0,
            MEAT: 0,
            EGG: 0,
            BAMBOO: 0,
        }
        self.tree_color = TreeColor.PINK
        self.solo_symbols = solo_card.pink_symbols
        self.lost_population: int = 0

    @property
    def plant_food(self) -> int:
        return self.eaten_food[PLANT]

    @plant_food.setter
    def plant_food(self, value: int) -> None:
        self.eaten_food[PLANT] = value

    @property
    def meat_food(self) -> int:
        return self.eaten_food[MEAT]

    @meat_food.setter
    def meat_food(self, value: int) -> None:
        self.eaten_food[MEAT] = value

    # SPRING
    @property
    def egg_food(self) -> int:
        return self.eaten_food[EGG]

    # SPRING
    @egg_food.setter
    def egg_food(self, value: int) -> None:
        self.eaten_food[EGG] = value

    # BAMBOO_GROVE
    @property
    def bamboo_food(self) -> int:
        return self.eaten_food[BAMBOO]

    # BAMBOO_GROVE
    @bamboo_food.setter
    def bamboo_food(self, value: int) -> None:
        self.eaten_food[BAMBOO] = value

    @property
    def attack_value(self) -> int:
        return self.size + sum(trait.attack_modifier for trait in self.traits)

    @property
    def defense_value(self) -> int:
        return self.size + sum(trait.defense_modifier for trait in self.traits)

    @property
    def forage_value(self) -> int:
        return self.size

    @property
    def total_food(self) -> int:
        return sum(self.eaten_food.values())

    @property
    def is_hungry(self) -> bool:
        return self.total_food < self.population

    @property
    def is_hunter(self) -> bool:
        return any(trait.hidden_hunter for trait in self.traits)

    @property
    def traits(self) -> list[Trait]:
        """Return the trait definitions carried by this species' cards."""
        return [card.trait for card in self.trait_cards]

    def count_trait_instance(self, trait: Trait) -> int:
        """Return the number of traits with the same effect ID."""
        return sum(existing_trait.effect_id == trait.effect_id for existing_trait in self.traits)

    def add_trait_card(self, card: TraitCard, *, max_traits: int) -> bool:
        """Give a trait to a species"""
        if self.can_species_take_trait(card, max_traits=max_traits):
            self.trait_cards.append(card)
            return True

        return False

    def can_species_take_trait(self, card: TraitCard, *, max_traits: int) -> bool:
        """Method to check if the species is able to be given the card as a trait"""
        take_trait = True

        # Max traits reached
        if len(self.trait_cards) >= max_traits and not (
            (
                # exception: The trait is a hidden hunter trait
                # and the pecies has the Hunter trait
                self.count_trait_instance(HUNTER) > 0
                and card.trait.hidden_hunter
            )
        ):
            take_trait = False

        # Species size >2 cannot take Avid Forager
        if card.trait.effect_id == AVID_FORAGER.effect_id and self.size > 2:
            take_trait = False

        # BAMBOO_GROVE: Hunters cannot take Monophagous
        if card.trait.effect_id == MONOPHAGOUS.effect_id and self.is_hunter:
            take_trait = False

        return take_trait

    def remove_trait_card(self, card: TraitCard) -> bool:
        if card not in self.trait_cards:
            return False

        self.trait_cards.remove(card)
        # BAMBOO_GROVE
        card.stored_food = {PLANT: 0, MEAT: 0, BAMBOO: 0}
        return True

    def replace_trait_card(
        self,
        old_card: TraitCard,
        new_card: TraitCard,
        *,
        max_traits: int,
    ) -> bool:
        if (
            old_card not in self.trait_cards
            or len(self.trait_cards) > max_traits
            or (new_card.trait.effect_id == AVID_FORAGER.effect_id and self.size > 2)
            # BAMBOO_GROVE
            or (new_card.trait.effect_id == MONOPHAGOUS.effect_id and self.is_hunter)
        ):
            return False

        card_index = self.trait_cards.index(old_card)
        self.trait_cards[card_index] = new_card
        # BAMBOO_GROVE
        old_card.stored_food = {PLANT: 0, MEAT: 0, BAMBOO: 0}
        return True

    def trait_count(self, trait_id: str):
        return sum(trait.effect_id == trait_id for trait in self.traits)

    def switch_tree_color(self):
        """Switch the tree color of the species."""
        if self.tree_color == TreeColor.PINK:
            self.tree_color = TreeColor.BLUE
            self.solo_symbols = self.solo_species.blue_symbols

        elif self.tree_color == TreeColor.BLUE:
            self.tree_color = TreeColor.PINK
            self.solo_symbols = self.solo_species.pink_symbols

        elif self.tree_color == TreeColor.PINK_LAST_ROUND:
            self.tree_color = TreeColor.BLUE_LAST_ROUND
            self.solo_symbols = self.solo_species.blue_symbols

        elif self.tree_color == TreeColor.BLUE_LAST_ROUND:
            self.tree_color = TreeColor.PINK_LAST_ROUND
            self.solo_symbols = self.solo_species.pink_symbols

    def last_round_tree(self):
        """Switch to the last round tree of the same color"""
        if self.tree_color == TreeColor.PINK:
            self.tree_color = TreeColor.PINK_LAST_ROUND
            self.solo_symbols = self.solo_species.pink_symbols_last_round

        elif self.tree_color == TreeColor.BLUE:
            self.tree_color = TreeColor.BLUE_LAST_ROUND
            self.solo_symbols = self.solo_species.blue_symbols_last_round
