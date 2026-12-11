"""Action application stub."""

from random import Random
from typing import TypeVar

from nature_solo_bot.const import (
    BAMBOO,
    BAMBOO_GROVE,
    ELEPHANT_GRAVEYARD,
    FOOD_DISCARD_PRIORITIES,
    SPRING,
)
from nature_solo_bot.game.model.card import Card
from nature_solo_bot.game.model.species import Species
from nature_solo_bot.game.model.trait_cards import MONOPHAGOUS

from ..game.model.player import Player
from ..game.model.state import GameState

T = TypeVar("T")


class ActionApplier:
    """Applies a selected action to the current game state."""

    def discard_card_for_watering_hole(
        state: GameState,
        player: Player,
        rng: Random,
        food_type: str,
    ):
        """Discard a card to add food to the watering hole.

        The Nature discard pile is face-up, so the most recently discarded card sits at the
        front of the list while the draw deck keeps its top at the back of the list.
        """
        rng.shuffle(player.hand)

        # Bamboo Grove needs to be separated from the others
        # BAMBOO_GROVE
        if BAMBOO_GROVE in state.modules:
            bamboo_cards = [card for card in player.hand if card.deck == BAMBOO_GROVE]
            other_cards = [card for card in player.hand if card.deck != BAMBOO_GROVE]
            rng.shuffle(bamboo_cards)
            rng.shuffle(other_cards)
            preferred_cards = bamboo_cards if food_type == BAMBOO else other_cards
            fallback_cards = other_cards if food_type == BAMBOO else bamboo_cards
            discarded_card = (preferred_cards or fallback_cards).pop()
            player.hand.remove(discarded_card)

        else:
            discarded_card: Card = player.hand.pop()

        discard_pile: list[Card] = state.trait_discard_pile(discarded_card)
        discard_pile.insert(0, discarded_card)

        # BAMBOO_GROVE
        if discarded_card.deck == BAMBOO_GROVE:
            state.watering_hole_bamboo += discarded_card.food_value

        else:
            state.watering_hole_plant += discarded_card.food_value

        # SPRING
        if SPRING in state.minimodules:
            state.watering_hole_egg[player] = state.watering_hole_egg.get(player, 0) + 1

    def kill_populations(state: GameState, loss: int, species: Species, player: Player):
        """Kill populations of a species"""
        for _ in range(min(loss, species.population)):
            ActionApplier.kill_one_population(state, species, player)

    # ELEPHANT_GRAVEYARD
    def kill_one_population(state: GameState, species: Species, player: Player):
        """Kill one population of a species"""
        # If the species is fully-fed, the killed population was carrying 1 food
        if species.total_food == species.population:
            # BAMBOO_GROVE
            priorities = FOOD_DISCARD_PRIORITIES[species.count_trait_instance(MONOPHAGOUS) > 0]

            for food_type in priorities:
                food_count = getattr(species, food_type)

                if food_count > 0:
                    setattr(species, food_type, food_count - 1)
                    break

        species.population -= 1
        species.lost_population += 1
        player.lost_population += 1

        # ELEPHANT_GRAVEYARD
        if ELEPHANT_GRAVEYARD in state.minimodules:
            state.elephant_graveyard_meat += 1

        # Killing the last species triggers extinction
        if species.population == 0:
            player.return_extinct_species(species)

    @staticmethod
    def draw_card(
        deck: list[T],
        rng: Random,
        discard: list[T] | None = None,
    ) -> T:
        """Remove and return the top card from a face-down draw deck.

        Discard piles are face-up, so their most recent card sits at index 0. Rebuilding a deck
        from a discard therefore needs to reverse the pile before appending it to the deck: the
        discard pile's top becomes the deck's top when the deck is later drawn from its end.
        """
        # Reshuffle the discard pile into the draw deck if the deck is empty.
        if not deck and discard:
            deck.extend(reversed(discard))
            discard.clear()
            rng.shuffle(deck)

        if not deck:
            raise RuntimeError("Cannot draw a card: the deck and discard pile are empty.")

        return deck.pop()
