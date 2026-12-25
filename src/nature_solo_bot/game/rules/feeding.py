from collections.abc import Iterable
from copy import copy
from dataclasses import dataclass
from random import Random

from nature_solo_bot.const import (
    BAMBOO,
    BAMBOO_GROVE,
    EGG,
    ELEPHANT_GRAVEYARD,
    MEAT,
    NATURE,
    PLANT,
    SPRING,
)

from ...engine.action_applier import ActionApplier
from ..model.player import Player
from ..model.species import Species
from ..model.state import GameState
from ..model.trait_cards import (
    ARBOREAL,
    AVID_FORAGER,
    CLAWED,
    FAST,
    FOLIVORE,
    HORNED,
    MONOPHAGOUS,
    OPPORTUNISTIC,
    ROOT_EATING,
    SCAVENGING,
    SOCIAL,
    STALKING,
    TERRITORIAL,
    TUSKED,
)


@dataclass(frozen=True)
class _AfterForageEvent:
    active_species: tuple[Species, ...]
    forager: Species
    plant_food_remaining: int
    state: GameState
    watering_hole_food: dict[str, int]
    tusked_species: tuple[Species, ...] | None


@dataclass(frozen=True)
class _AfterHuntEvent:
    active_species: tuple[Species, ...]
    hunter: Species
    plant_food_remaining: int
    state: GameState
    watering_hole_food: dict[str, int]


class FeedingRules:

    @staticmethod
    def take_feeding_turn(
        state: GameState,
        active_player: Player,
        rng: Random,
    ) -> None:
        """Feed or starve one species according to the solo feeding priority."""
        # skip the player if it passed already
        if active_player.passing:
            return

        # SPRING
        # Discard an egg to add a population
        if (
            SPRING in state.minimodules
            and state.watering_hole_egg.get(active_player, 0) > 0
            and not FeedingRules.hungry_opportunistic(state, active_player)
        ):
            FeedingRules.discard_egg(state, active_player)

        ordered_species = FeedingRules.choose_species_to_feed(state, active_player)

        if not ordered_species:
            active_player.passing = True
            return

        successful_feeding = False

        # SPRING
        # Eat an available egg before choosing another feeding action.
        if SPRING in state.minimodules:
            for species in ordered_species:
                if species.is_hunter or species.count_trait_instance(OPPORTUNISTIC) == 0:
                    continue

                if FeedingRules.forage_for_eggs(state, species, active_player) <= 0:
                    continue

                FeedingRules._dispatch_after_forage(
                    active_player.species,
                    species,
                    state.watering_hole_food[PLANT],
                    state,
                    state.watering_hole_food,
                )
                successful_feeding = True
                break

        if successful_feeding:
            return

        # main loop over the species that can feed
        for species in ordered_species:
            # foragers feed first
            if not species.is_hunter:
                # foragers check each available food type in order of priority
                _, food_type = FeedingRules.food_type_eating_priorities(
                    state, active_player, species
                )

                if not FeedingRules._forage_once(state, active_player, species, food_type, rng):
                    continue

                FeedingRules._dispatch_after_forage(
                    active_player.species,
                    species,
                    state.watering_hole_food[PLANT],
                    state,
                    state.watering_hole_food,
                )

                for _ in range(species.trait_count(AVID_FORAGER.effect_id)):
                    if species.count_trait_instance(MONOPHAGOUS) > 0:
                        _, food_type = FeedingRules.food_type_eating_priorities(
                            state, active_player, species
                        )

                    food_type = FeedingRules._fallback_food_type_if_empty(
                        state, active_player, food_type
                    )

                    if not FeedingRules._forage_once(state, active_player, species, food_type, rng):
                        break

                    FeedingRules._dispatch_after_forage(
                        active_player.species,
                        species,
                        state.watering_hole_food[PLANT],
                        state,
                        state.watering_hole_food,
                    )

                successful_feeding = True
                break

            if FeedingRules.hunt(state, active_player, species):
                successful_feeding = True

                # Triggering Scavenging
                FeedingRules._dispatch_after_hunt(
                    active_player.species,
                    species,
                    state.watering_hole_food[PLANT],
                    state,
                    state.watering_hole_food,
                )

                break

        if not successful_feeding:
            # ELEPHANT_GRAVEYARD
            # Feed the remaining hungry Scavenging species.
            if (
                not successful_feeding
                and ELEPHANT_GRAVEYARD in state.minimodules
                and state.elephant_graveyard_meat > 0
            ):
                successful_feeding = FeedingRules.eat_from_elephant_graveyard(state, active_player)

        if not successful_feeding:
            starving_species = FeedingRules.choose_species_to_starve(active_player)[0]
            FeedingRules.starve(state, starving_species, active_player)

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def eat_from_elephant_graveyard(state: GameState, active_player: Player) -> bool:
        """
        ELEPHANT GRAVEYARD
        Eating from the elephant graveyard for Scanveging species
        """
        hungry_scavenging_species = [
            species
            for species in active_player.species
            if species.is_hungry and SCAVENGING in species.traits
        ]

        if not hungry_scavenging_species:
            successful_feeding = False

        else:
            # Eating from the EG is not a foraging or hunting, it's a separate feeding action
            meat_eaten_from_graveyard = FeedingRules.eat(
                hungry_scavenging_species[0], MEAT, 1, state.elephant_graveyard_meat
            )
            state.elephant_graveyard_meat -= meat_eaten_from_graveyard
            successful_feeding = True

        return successful_feeding

    # BAMBOO_GROVE
    @staticmethod
    def triggering_root_eating(state, species):
        FeedingRules._apply_root_eating(
            species,
            state.watering_hole_food,
            (candidate for player in state.players for candidate in player.species),
        )

    # BAMBOO_GROVE
    @staticmethod
    def _apply_root_eating(
        species: Species,
        watering_hole_food: dict[str, int],
        tusked_species: Iterable[Species] | None = None,
    ) -> None:
        for _ in range(species.trait_count(ROOT_EATING.effect_id)):
            # Activates only if there are any plant or bamboo left in the WH
            if not any(watering_hole_food[food] > 0 for food in (PLANT, BAMBOO)):
                break

            # Discard food only if the species is not hungry
            if not species.is_hungry:
                food_type = PLANT if watering_hole_food[PLANT] > 0 else BAMBOO
                watering_hole_food[food_type] -= 1

                if watering_hole_food[PLANT] == 0 and watering_hole_food[BAMBOO] == 0:
                    FeedingRules._trigger_trait_feeding(
                        tusked_species or (),
                        TUSKED.effect_id,
                        1,
                        MEAT,
                    )

                continue

            # if there's only one food type in the WH, take it
            if watering_hole_food[PLANT] == 0:
                food_type = BAMBOO

            elif watering_hole_food[BAMBOO] == 0:
                food_type = PLANT

            # otherwise, prefer plant food unless Monophagous
            else:
                food_type = BAMBOO if species.count_trait_instance(MONOPHAGOUS) > 0 else PLANT

            eaten = FeedingRules.eat(species, food_type, 1, watering_hole_food[food_type])
            watering_hole_food[food_type] -= eaten

            if watering_hole_food[PLANT] == 0 and watering_hole_food[BAMBOO] == 0:
                FeedingRules._trigger_trait_feeding(
                    tusked_species or (),
                    TUSKED.effect_id,
                    1,
                    MEAT,
                )

    @staticmethod
    def food_type_eating_priorities(
        state: GameState, active_player: Player, species: Species
    ) -> tuple[int, str]:
        """Choose the forage source using projected food gain and Bamboo Grove priorities."""
        plant_available = FeedingRules.get_available_food(state, active_player, PLANT)
        available_food = plant_available, PLANT

        # BAMBOO_GROVE
        if BAMBOO_GROVE in state.modules:
            bamboo_available = FeedingRules.get_available_food(state, active_player, BAMBOO)

            # A species with Monophagous will only forage for plant
            # if no bamboo is available
            if species.count_trait_instance(MONOPHAGOUS) > 0:
                if bamboo_available > 0:
                    available_food = bamboo_available, BAMBOO

            # Non-Monophagous species will only forage for bamboo
            # if they can feed more population by doing so
            if bamboo_available > 0:
                plant_gain = FeedingRules._projected_food_gain_from_forage(
                    state,
                    active_player,
                    species,
                    plant_available,
                    PLANT,
                )
                bamboo_gain = FeedingRules._projected_food_gain_from_forage(
                    state,
                    active_player,
                    species,
                    bamboo_available,
                    BAMBOO,
                )

                if bamboo_gain > plant_gain:
                    available_food = bamboo_available, BAMBOO

        return available_food

    @staticmethod
    def _forage_with_refill(
        state: GameState,
        player: Player,
        species: Species,
        food_type: str,
        rng: Random,
    ) -> bool:
        """Forage once, discarding cards first when the watering hole needs food."""
        while player.hand:
            for card in player.hand:
                if not hasattr(card, "deck"):
                    card.deck = NATURE
            available_food = FeedingRules.get_available_food(state, player, food_type)
            forage_amount = FeedingRules.food_taken_in_one_forage(
                species,
                available_food,
                food_type,
            )

            if state.watering_hole_food[food_type] >= forage_amount:
                break

            ActionApplier.discard_card_for_watering_hole(state, player, rng, food_type)

        if state.watering_hole_food[food_type] <= 0:
            return False

        before_food = species.total_food
        FeedingRules.forage(state, species, food_type)
        return species.total_food > before_food

    @staticmethod
    def _forage_once(
        state: GameState,
        player: Player,
        species: Species,
        food_type: str,
        rng: Random,
    ) -> bool:
        """Feed once from the watering hole when possible, otherwise from Territorial."""
        if FeedingRules._forage_with_refill(state, player, species, food_type, rng):
            return True

        return FeedingRules._forage_from_territorial(species)

    @staticmethod
    def _fallback_food_type_if_empty(
        state: GameState,
        player: Player,
        food_type: str,
    ) -> str:
        """Switch to the other Bamboo Grove food type when the preferred type is exhausted."""
        # BAMBOO_GROVE
        if BAMBOO_GROVE not in state.modules:
            return food_type

        other_food_type = BAMBOO if food_type == PLANT else PLANT

        if FeedingRules.get_available_food(state, player, food_type) > 0:
            return food_type

        if FeedingRules.get_available_food(state, player, other_food_type) > 0:
            return other_food_type

        return food_type

    @staticmethod
    def choose_species_to_feed(
        state: GameState,
        active_player: Player,
    ) -> list[Species]:
        """Return foragers by projected total food gain, followed by hunters oldest-first."""
        hungry_species = [species for species in active_player.species if species.is_hungry]
        # for each forager, count the projected food gain from foraging,
        # including any triggered effects, and sort by that value
        foragers = []
        for index, species in enumerate(hungry_species):
            if species.is_hunter:
                continue

            available_food, food_type = FeedingRules.food_type_eating_priorities(
                state, active_player, species
            )
            foragers.append(
                (
                    index,
                    species,
                    FeedingRules._projected_food_gain_from_forage(
                        state, active_player, species, available_food, food_type
                    ),
                )
            )
        foragers.sort(key=lambda candidate: (-candidate[2], candidate[0]))
        hunters = [species for species in hungry_species if species.is_hunter]
        return [species for _, species, _ in foragers] + hunters

    @staticmethod
    def _projected_food_gain_from_forage(
        state: GameState,
        active_player: Player,
        forager: Species,
        available_food: int,
        food_type: str = PLANT,
    ) -> int:
        """Project all forages and triggers, valuing each discarded card at three food."""
        # BAMBOO_GROVE
        all_species = [species for player in state.players for species in player.species]
        simulated_species = {}

        for species in all_species:
            simulated = copy(species)
            # Food is mutated during the simulation, so it must not be shared with live state.
            simulated.eaten_food = species.eaten_food.copy()
            simulated.trait_cards = [copy(card) for card in species.trait_cards]
            for simulated_card, original_card in zip(simulated.trait_cards, species.trait_cards):
                simulated_card.stored_food = original_card.stored_food.copy()
            simulated_species[id(species)] = simulated

        simulated_forager = simulated_species[id(forager)]
        simulated_active_species = [
            simulated_species[id(species)] for species in active_player.species
        ]
        simulated_watering_hole_food = state.watering_hole_food.copy()

        remaining_cards_by_type = {
            BAMBOO: sum(getattr(card, "deck", None) == BAMBOO_GROVE for card in active_player.hand),
            PLANT: sum(getattr(card, "deck", None) != BAMBOO_GROVE for card in active_player.hand),
        }

        # Avid Forager gives the species an additional forage for each copy of the trait.
        for _ in range(1 + forager.trait_count(AVID_FORAGER.effect_id)):
            simulated_food_type = food_type
            if forager.count_trait_instance(MONOPHAGOUS) > 0:
                bamboo_available = (
                    simulated_watering_hole_food[BAMBOO] + 3 * remaining_cards_by_type[BAMBOO]
                )
                simulated_food_type = BAMBOO if bamboo_available > 0 else PLANT

            remaining_cards = remaining_cards_by_type[simulated_food_type]
            simulated_available_food = (
                simulated_watering_hole_food[simulated_food_type] + 3 * remaining_cards
            )
            territorial_fed = False
            food_eaten = 0

            while remaining_cards:
                forage_amount = FeedingRules.food_taken_in_one_forage(
                    simulated_forager,
                    simulated_available_food,
                    simulated_food_type,
                )
                if simulated_watering_hole_food[simulated_food_type] >= forage_amount:
                    break

                # Each discarded card adds three food to its matching watering-hole supply.
                simulated_watering_hole_food[simulated_food_type] += 3
                remaining_cards_by_type[simulated_food_type] -= 1

                remaining_cards -= 1

            if simulated_watering_hole_food[simulated_food_type] > 0:
                food_eaten = FeedingRules.eat(
                    simulated_forager,
                    simulated_food_type,
                    simulated_forager.forage_value,
                    available_from_source=simulated_watering_hole_food[simulated_food_type],
                )
                simulated_watering_hole_food[simulated_food_type] -= food_eaten
            else:
                territorial_fed = FeedingRules._projected_territorial_forage(simulated_forager)

            if not territorial_fed and food_eaten <= 0:
                break

            # Tusked triggers only when a forage empties the entire watering hole.
            simulated_total_food = sum(
                amount
                for food_type, amount in simulated_watering_hole_food.items()
                if food_type != EGG
            ) + sum(simulated_watering_hole_food[EGG].values())
            if not territorial_fed and food_eaten > 0 and simulated_total_food == 0:
                FeedingRules._trigger_trait_feeding(
                    simulated_species.values(),
                    TUSKED.effect_id,
                    1,
                    MEAT,
                )

            FeedingRules._dispatch_after_forage(
                simulated_active_species,
                simulated_forager,
                simulated_watering_hole_food[PLANT],
                state,
                simulated_watering_hole_food,
                simulated_species.values(),
            )

        # Compare the total additional food the player's species would gain from this forage.
        return sum(
            simulated.total_food - original.total_food
            for original, simulated in zip(active_player.species, simulated_active_species)
        )

    @staticmethod
    def get_available_food(state: GameState, active_player: Player, food_type: str = PLANT) -> int:
        """Calculate watering-hole food plus potential food from cards in hand."""
        # BAMBOO_GROVE
        bamboo_grove_cards = sum(
            getattr(card, "deck", None) == BAMBOO_GROVE for card in active_player.hand
        )
        non_bg_cards = len(active_player.hand) - bamboo_grove_cards

        if food_type == BAMBOO:
            return state.watering_hole_food[BAMBOO] + 3 * bamboo_grove_cards

        return state.watering_hole_food[food_type] + 3 * non_bg_cards

    @staticmethod
    def choose_species_to_starve(active_player: Player) -> list[Species]:
        """Choose the oldest hungry hunter, then unfed and remaining foragers."""
        hunters = [
            species for species in active_player.species if species.is_hungry and species.is_hunter
        ]
        unfed_foragers = sorted(
            [
                species
                for species in active_player.species
                if species.total_food == 0 and not species.is_hunter
            ],
            key=lambda species: (species.population, species.round_created),
        )
        foragers = [
            species
            for species in active_player.species
            if species.is_hungry and not species.is_hunter and species not in unfed_foragers
        ]
        return hunters + unfed_foragers + foragers

    def forage(state: GameState, forager: Species, food_type: str = PLANT):
        """Forage feeding action"""
        food_eaten = FeedingRules.eat(
            forager,
            food_type,
            forager.forage_value,
            available_from_source=state.watering_hole_food[food_type],
        )
        FeedingRules.remove_watering_hole_food(state, food_eaten, food_type)

    # SPRING
    def forage_for_eggs(state: GameState, forager: Species, active_player: Player) -> int:
        """Forage for an opponent's eggs before other food, then use own eggs if necessary."""
        opponent = state.get_opponent(active_player)
        opponent_eggs = state.watering_hole_egg.get(opponent, 0)
        own_eggs = state.watering_hole_egg.get(active_player, 0)

        if opponent_eggs > 0:
            available_eggs = opponent_eggs + own_eggs

        elif FeedingRules.get_available_food(state, active_player, PLANT) == 0:
            available_eggs = own_eggs

        else:
            return 0

        if available_eggs <= 0:
            return 0

        food_eaten = FeedingRules.eat(
            forager,
            EGG,
            1,
            available_from_source=available_eggs,
        )
        FeedingRules.remove_watering_hole_food(state, food_eaten, EGG, active_player)
        return food_eaten

    # SPRING
    def hungry_opportunistic(state: GameState, active_player: Player) -> bool:
        """Check if the player has any hungry Opportunistic species."""
        hungry_opportunistic = False

        if any(
            species.is_hungry and species.count_trait_instance(OPPORTUNISTIC) > 0
            for species in active_player.species
        ):
            hungry_opportunistic = True

        return hungry_opportunistic

    # SPRING
    def discard_egg(state: GameState, active_player: Player) -> None:
        """Discard an egg to increase the population of the oldest Opportunistic species,
        or the oldest species."""
        if not active_player.species:
            return

        if state.watering_hole_egg.get(active_player, 0) <= 0:
            return

        opportunistic_species = [
            species
            for species in active_player.species
            if species.count_trait_instance(OPPORTUNISTIC) > 0
        ]
        candidates = opportunistic_species or active_player.species
        oldest_species = min(candidates, key=lambda species: species.round_created)
        oldest_species.population += 1
        state.watering_hole_egg[active_player] -= 1

    # BAMBOO_GROVE
    @staticmethod
    def _forage_from_territorial(
        forager: Species,
    ) -> bool:
        """Eat stored food from the forager's Territorial cards once."""
        territorial_cards = [
            card for card in forager.trait_cards if card.trait.effect_id == TERRITORIAL.effect_id
        ]

        food_types = (
            (BAMBOO, PLANT) if forager.count_trait_instance(MONOPHAGOUS) > 0 else (PLANT, BAMBOO)
        )
        for food_type in food_types:
            available = sum(card.stored_food[food_type] for card in territorial_cards)
            if available <= 0:
                continue

            food_eaten = FeedingRules.eat(
                forager,
                food_type,
                forager.forage_value,
                available_from_source=available,
            )
            remaining = food_eaten
            for card in territorial_cards:
                stored = card.stored_food[food_type]
                consumed = min(stored, remaining)
                card.stored_food[food_type] -= consumed
                remaining -= consumed
                if remaining == 0:
                    break

            return food_eaten > 0

        return False

    @staticmethod
    def _projected_territorial_forage(forager: Species) -> bool:
        """Simulate one Territorial forage on copied trait cards."""
        territorial_cards = [
            card for card in forager.trait_cards if card.trait.effect_id == TERRITORIAL.effect_id
        ]

        food_types = (
            (BAMBOO, PLANT) if forager.count_trait_instance(MONOPHAGOUS) > 0 else (PLANT, BAMBOO)
        )
        for food_type in food_types:
            available = sum(card.stored_food[food_type] for card in territorial_cards)
            if available <= 0:
                continue

            food_eaten = FeedingRules.eat(
                forager,
                food_type,
                forager.forage_value,
                available_from_source=available,
            )
            remaining = food_eaten
            for card in territorial_cards:
                stored = card.stored_food[food_type]
                consumed = min(stored, remaining)
                card.stored_food[food_type] -= consumed
                remaining -= consumed
                if remaining == 0:
                    break

            return food_eaten > 0

        return False

    def hunt(state: GameState, player: Player, hunter: Species):
        """Hunt feeding action"""
        # Find valid targets and calculate losses
        possible_preys = FeedingRules.find_valid_targets(state, hunter)

        if not possible_preys:
            return False

        least_dangerous_preys = FeedingRules.count_own_losses(
            hunter,
            possible_preys,
            player,
        )
        chosen_prey, _ = FeedingRules.sort_preys(player, least_dangerous_preys)[0]
        prey_owner = next(
            (candidate for candidate in state.players if chosen_prey in candidate.species),
            None,
        )
        if prey_owner is None:
            raise ValueError("The selected prey does not belong to a player in the game state.")

        hunter_loss = FeedingRules.hunter_loss_caused_by_prey(chosen_prey, hunter)
        # Actual hunt action
        FeedingRules.eat(hunter, MEAT, chosen_prey.size)
        ActionApplier.kill_one_population(state, chosen_prey, prey_owner)

        if hunter_loss > 0:
            ActionApplier.kill_populations(state, hunter_loss, hunter, player)

        return True

    @staticmethod
    def hunter_loss_caused_by_prey(prey: Species, hunting_species: Species) -> int:
        """Return hunter populations lost to the prey's Horned traits."""
        return min(
            prey.size * prey.count_trait_instance(HORNED),
            hunting_species.population,
        )

    @staticmethod
    def remove_watering_hole_food(
        state: GameState,
        amount: int,
        food_type: str = PLANT,
        active_player: Player | None = None,
    ) -> None:
        """Remove food from the watering hole."""
        # SPRING
        if SPRING in state.minimodules and food_type == EGG:
            remaining_to_remove = max(0, amount)
            opponent = state.get_opponent(active_player) if active_player is not None else None
            opponent_eggs = state.watering_hole_egg.get(opponent, 0)
            opponent_food_to_remove = min(remaining_to_remove, opponent_eggs)
            food_removed = opponent_food_to_remove

            if opponent is not None:
                state.watering_hole_egg[opponent] -= opponent_food_to_remove

            remaining_to_remove -= opponent_food_to_remove

            if active_player is not None:
                own_eggs = state.watering_hole_egg.get(active_player, 0)
                own_food_to_remove = min(remaining_to_remove, own_eggs)
                state.watering_hole_egg[active_player] -= own_food_to_remove
                food_removed += own_food_to_remove

            if food_removed == 0:
                return
        else:
            food_to_remove = min(max(0, amount), state.watering_hole_food[food_type])

            if food_to_remove == 0:
                return

            state.watering_hole_food[food_type] -= food_to_remove

        if state.total_watering_hole_food == 0:
            FeedingRules._trigger_trait_feeding(
                (species for player in state.players for species in player.species),
                TUSKED.effect_id,
                1,
                MEAT,
            )

    @staticmethod
    def _trigger_trait_feeding(
        species_list: Iterable[Species], trait_id: str, food_per_trigger: int, food_type: str
    ) -> None:
        """Managed the triggered effects that make a species eat."""
        for species in species_list:
            for _ in range(species.trait_count(trait_id)):
                food_to_eat = min(
                    food_per_trigger,
                    max(0, species.population - species.total_food),
                )
                FeedingRules.eat(species, food_type, food_to_eat)

    @staticmethod
    def _dispatch_after_forage(
        active_species: Iterable[Species],
        forager: Species,
        plant_food_remaining: int,
        state: GameState,
        watering_hole_food: dict[str, int],
        tusked_species: Iterable[Species] | None = None,
    ) -> None:
        """Dispatch the effects that listen for a completed forage."""
        event = _AfterForageEvent(
            active_species=tuple(active_species),
            forager=forager,
            plant_food_remaining=plant_food_remaining,
            state=state,
            watering_hole_food=watering_hole_food,
            tusked_species=(tuple(tusked_species) if tusked_species is not None else None),
        )
        for handler in (
            FeedingRules._on_after_forage_opportunistic,
            FeedingRules._on_after_forage_folivore,
            FeedingRules._on_after_forage_root_eating,
        ):
            handler(event)

    @staticmethod
    def _on_after_forage_opportunistic(event: _AfterForageEvent) -> None:
        if event.plant_food_remaining > 0:
            FeedingRules._trigger_trait_feeding(
                event.active_species,
                OPPORTUNISTIC.effect_id,
                2,
                MEAT,
            )

    @staticmethod
    def _on_after_forage_folivore(event: _AfterForageEvent) -> None:
        if BAMBOO_GROVE not in event.state.modules:
            return

        FeedingRules._trigger_trait_feeding(
            (species for species in event.active_species if species is not event.forager),
            FOLIVORE.effect_id,
            1,
            PLANT,
        )

    @staticmethod
    def _on_after_forage_root_eating(event: _AfterForageEvent) -> None:
        if BAMBOO_GROVE not in event.state.modules:
            return

        tusked_species = event.tusked_species
        if tusked_species is None:
            tusked_species = tuple(
                species for player in event.state.players for species in player.species
            )

        FeedingRules._apply_root_eating(
            event.forager,
            event.watering_hole_food,
            tusked_species,
        )

    @staticmethod
    def _dispatch_after_hunt(
        active_species: Iterable[Species],
        hunter: Species,
        plant_food_remaining: int,
        state: GameState,
        watering_hole_food: dict[str, int],
    ) -> None:
        """Dispatch the effects that listen for a completed hunt."""
        event = _AfterHuntEvent(
            active_species=tuple(active_species),
            hunter=hunter,
            plant_food_remaining=plant_food_remaining,
            state=state,
            watering_hole_food=watering_hole_food,
        )
        for handler in (
            FeedingRules._on_after_hunt_scavenging,
            FeedingRules._on_after_hunt_opportunistic,
        ):
            handler(event)

    @staticmethod
    def _on_after_hunt_opportunistic(event: _AfterHuntEvent) -> None:
        if event.plant_food_remaining > 0:
            FeedingRules._trigger_trait_feeding(
                event.active_species,
                OPPORTUNISTIC.effect_id,
                2,
                MEAT,
            )

    # ELEPHANT_GRAVEYARD
    @staticmethod
    def _on_after_hunt_scavenging(event: _AfterHuntEvent) -> None:
        FeedingRules._trigger_trait_feeding(
            (species for player in event.state.players for species in player.species),
            SCAVENGING.effect_id,
            2 if not ELEPHANT_GRAVEYARD in event.state.minimodules else 1,
            MEAT,
        )

    @staticmethod
    def _food_amount_to_eat(
        species: Species,
        food_type: str,
        base_amount: int,
        available_from_source: int | None = None,
    ) -> int:
        social_count = species.count_trait_instance(SOCIAL)
        bonus = 2 * social_count

        # BAMBOO_GROVE
        arboreal_count = species.count_trait_instance(ARBOREAL)
        bonus += arboreal_count

        if food_type == PLANT:
            clawed_count = species.count_trait_instance(CLAWED)
            bonus += 2 * clawed_count

        limits = [
            base_amount + bonus,
            max(0, species.population - species.total_food),
        ]

        if available_from_source is not None:
            limits.append(max(0, available_from_source))

        return min(limits)

    @staticmethod
    def eat(
        species: Species,
        food_type: str,
        base_amount: int,
        available_from_source: int | None = None,
    ) -> int:
        amount = FeedingRules._food_amount_to_eat(
            species, food_type, base_amount, available_from_source
        )

        if food_type == PLANT:
            species.plant_food += amount

        # BAMBOO_GROVE
        elif food_type == BAMBOO:
            species.bamboo_food += amount

        elif food_type == EGG:
            species.egg_food += amount

        else:
            species.meat_food += amount

        return amount

    def starve(state: GameState, species: Species, player: Player):
        """Define the starve action"""
        ActionApplier.kill_one_population(state, species, player)

    @staticmethod
    def food_taken_in_one_forage(
        species: Species, available_food: int, food_type: str = PLANT
    ) -> int:
        return FeedingRules._food_amount_to_eat(
            species,
            food_type,
            species.forage_value,
            available_from_source=available_food,
        )

    @staticmethod
    def find_valid_targets(state: GameState, hunting_species: Species) -> list[Species]:
        """Find all possible prey for this hunter"""
        valid_targets = []

        for player in state.players:
            for species in player.species:
                if FeedingRules.is_valid_target(species, hunting_species):
                    valid_targets.append(species)

        return valid_targets

    @staticmethod
    def is_valid_target(possible_prey: Species, hunting_species: Species) -> bool:
        """Check if the species is a valid target for hunting"""
        is_valid = True

        # Cannot hunt itself
        if possible_prey is hunting_species:
            is_valid = False

        # Cannot hunt a species with a defense value strictly greater than its attack value
        if possible_prey.defense_value > hunting_species.attack_value:
            is_valid = False

        # BAMBOO_GROVE
        if any(trait.is_evasive for trait in possible_prey.traits) and (
            hunting_species.count_trait_instance(STALKING) == 0 or possible_prey.is_hungry
        ):
            # Cannot hunt a species with more Fast traits than itself
            if possible_prey.count_trait_instance(FAST) > hunting_species.count_trait_instance(
                FAST
            ):
                is_valid = False

            # BAMBOO_GROVE: Cannot hunt a species with Arboreal if hunter is not Arboreal
            if (
                possible_prey.count_trait_instance(ARBOREAL) > 0
                and hunting_species.count_trait_instance(ARBOREAL) == 0
            ):
                is_valid = False

        return is_valid

    @staticmethod
    def count_own_losses(
        hunter: Species,
        possible_preys: list[Species],
        player: Player,
    ) -> list[tuple[Species, int]]:
        """Sort the species by number of hunter's population losses"""
        loss_per_prey = {}

        for prey in possible_preys:
            own_prey_loss = int(prey in player.species)
            hunter_loss = FeedingRules.hunter_loss_caused_by_prey(prey, hunter)
            loss_per_prey[prey] = own_prey_loss + hunter_loss

        if not loss_per_prey:
            return []

        minimum_losses = min(loss_per_prey.values())
        least_dangerous_preys = [
            (prey, losses) for prey, losses in loss_per_prey.items() if losses == minimum_losses
        ]
        return least_dangerous_preys

    @staticmethod
    def sort_preys(
        player: Player,
        preys: list[tuple[Species, int]],
    ) -> list[tuple[Species, int]]:
        """Sort opponent-owned prey first, then by size and age."""
        return sorted(
            preys,
            key=lambda prey_and_loss: (
                prey_and_loss[0] in player.species,
                prey_and_loss[0].size,
                prey_and_loss[0].round_created,
            ),
        )
