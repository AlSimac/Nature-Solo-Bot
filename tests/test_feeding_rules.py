import unittest
from random import Random
from types import SimpleNamespace
from unittest.mock import patch

from src.nature_solo_bot.const import BAMBOO, EGG, PLANT, SPRING
from src.nature_solo_bot.engine.action_applier import ActionApplier
from src.nature_solo_bot.game.model.hunter_card import HunterCard
from src.nature_solo_bot.game.model.modules import BAMBOO_GROVE
from src.nature_solo_bot.game.model.player import Player
from src.nature_solo_bot.game.model.solo_species import SoloSpecies
from src.nature_solo_bot.game.model.species import Species
from src.nature_solo_bot.game.model.state import GameState
from src.nature_solo_bot.game.model.trait_card import TraitCard
from src.nature_solo_bot.game.model.trait_cards import (
    AVID_FORAGER,
    CLAWED,
    FAST,
    FOLIVORE,
    HORNED,
    MONOPHAGOUS,
    OPPORTUNISTIC,
    PLATED,
    ROOT_EATING,
    SCAVENGING,
    SOCIAL,
    TUSKED,
    TERRITORIAL,
)
from src.nature_solo_bot.game.rules.feeding import FeedingRules


class FeedingRulesTest(unittest.TestCase):
    def test_take_feeding_turn_skips_player_that_already_passed(self):
        player, opponent = Player.init_two_players()
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 2
        player.species.append(species)
        player.passing = True
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 1, opponent: 0}

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(species.population, 2)
        self.assertEqual(state.watering_hole_egg[player], 1)

    def test_discard_egg_then_orders_newly_hungry_species(self):
        player, opponent = Player.init_two_players()
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 1
        species.plant_food = 1
        player.species.append(species)
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 1, opponent: 0}
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(species.population, 2)
        self.assertEqual(species.plant_food, 2)
        self.assertEqual(state.watering_hole_egg[player], 0)

    def test_hungry_opportunistic_prevents_egg_discard(self):
        player, opponent = Player.init_two_players()
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 2
        species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.append(species)
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 1, opponent: 0}
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(species.population, 2)
        self.assertEqual(state.watering_hole_egg[player], 1)

    def test_opportunistic_forager_eats_opponent_egg_before_other_food(self):
        player, opponent = Player.init_two_players()
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 3
        forager.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.append(forager)
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 0, opponent: 1}
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.egg_food, 1)
        self.assertEqual(state.watering_hole_egg[opponent], 0)
        self.assertEqual(state.watering_hole_plant, 5)

    def test_opponent_egg_preempts_higher_gain_non_opportunistic_forage(self):
        player, opponent = Player.init_two_players()
        high_gain_forager = Species(solo_card=SoloSpecies(), round_created=1)
        high_gain_forager.population = 3
        high_gain_forager.size = 3
        opportunistic_forager = Species(solo_card=SoloSpecies(), round_created=2)
        opportunistic_forager.population = 5
        opportunistic_forager.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([high_gain_forager, opportunistic_forager])
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 0, opponent: 1}
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(opportunistic_forager.egg_food, 1)
        self.assertEqual(opportunistic_forager.meat_food, 2)
        self.assertEqual(state.watering_hole_egg[opponent], 0)
        self.assertEqual(high_gain_forager.plant_food, 0)
        self.assertEqual(state.watering_hole_plant, 5)

    def test_social_opportunistic_forager_eats_opponent_then_own_eggs(self):
        player, opponent = Player.init_two_players()
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 10
        forager.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        forager.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        player.species.append(forager)
        state = GameState(minimodules=[SPRING])
        state.players = [player, opponent]
        state.watering_hole_egg = {player: 2, opponent: 1}
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.egg_food, 3)
        self.assertEqual(state.watering_hole_egg, {player: 0, opponent: 0})
        self.assertEqual(state.watering_hole_plant, 5)

    def test_game_state_get_opponent_returns_the_other_player_object(self):
        player = Player(name="Rani", player_id=1)
        opponent = Player(name="Radwin", player_id=2)
        state = GameState()
        state.players = [player, opponent]

        self.assertIs(state.get_opponent(player), opponent)
        self.assertIs(state.get_opponent(opponent), player)

    def test_game_state_has_bamboo_food_key_without_bamboo_grove(self):
        state = GameState()

        self.assertEqual(state.watering_hole_food[BAMBOO], 0)

    def test_total_watering_hole_food_counts_both_players_eggs(self):
        state = GameState(modules=[BAMBOO_GROVE])
        first_player, second_player = Player.init_two_players()
        state.players = [first_player, second_player]
        state.watering_hole_egg = {first_player: 2, second_player: 3}
        state.watering_hole_plant = 4
        state.watering_hole_bamboo = 1

        self.assertEqual(state.total_watering_hole_food, 10)

    # ELEPHANT_GRAVEYARD
    def test_elephant_graveyard_string_name_triggers_population_loss_food(self):
        state = GameState(minimodules=["Elephant Graveyard"])
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 2
        player = Player(name="Elephant Graveyard test")

        ActionApplier.kill_one_population(state, species, player)

        self.assertEqual(state.elephant_graveyard_meat, 1)

    def test_bamboo_grove_discards_preferred_card_or_falls_back_to_other_deck(self):
        nature_card = SimpleNamespace(deck="nature", food_value=2)
        bamboo_card = SimpleNamespace(deck=BAMBOO_GROVE, food_value=3)

        for food_type, hand, expected_card in (
            ("bamboo_food", [nature_card, bamboo_card], bamboo_card),
            ("plant_food", [nature_card, bamboo_card], nature_card),
            ("bamboo_food", [nature_card], nature_card),
            ("plant_food", [bamboo_card], bamboo_card),
        ):
            with self.subTest(food_type=food_type, hand=hand):
                state = GameState(modules=[BAMBOO_GROVE])
                player = Player(name="Food priority test")
                player.hand = list(hand)

                ActionApplier.discard_card_for_watering_hole(
                    state, player, Random(1), food_type
                )

                self.assertIn(expected_card, state.trait_discard_pile(expected_card))
                self.assertNotIn(expected_card, player.hand)

    def test_monophagous_forager_uses_plant_only_when_bamboo_is_unavailable(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 2
        state.watering_hole_bamboo = 1

        self.assertEqual(
            FeedingRules.food_type_eating_priorities(state, player, forager),
            (1, "bamboo_food"),
        )

        state.watering_hole_bamboo = 0
        self.assertEqual(
            FeedingRules.food_type_eating_priorities(state, player, forager),
            (2, "plant_food"),
        )

    def test_non_monophagous_forager_chooses_bamboo_for_greater_projected_trait_gain(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 3
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 1
        state.watering_hole_bamboo = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.bamboo_food, 1)
        self.assertEqual(forager.plant_food, 0)
        self.assertEqual(opportunistic_species.meat_food, 2)
        self.assertEqual(state.watering_hole_plant, 1)

    def test_non_monophagous_forager_prefers_plant_when_projected_gains_tie(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 1
        state.watering_hole_bamboo = 1

        self.assertEqual(
            FeedingRules.food_type_eating_priorities(state, player, forager),
            (1, "plant_food"),
        )

    def test_population_loss_discards_one_food_by_trait_priority(self):
        for is_monophagous, expected_food_type in (
            (True, "plant_food"),
            (False, "bamboo_food"),
        ):
            with self.subTest(is_monophagous=is_monophagous):
                species = Species(solo_card=SoloSpecies(), round_created=1)
                species.population = 3
                species.plant_food = 1
                species.meat_food = 1
                species.bamboo_food = 1
                if is_monophagous:
                    species.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)

                player = Player(name="Food priority test")
                ActionApplier.kill_one_population(GameState(), species, player)

                self.assertEqual(
                    (species.plant_food, species.meat_food, species.bamboo_food),
                    tuple(
                        0 if food_type == expected_food_type else 1
                        for food_type in ("plant_food", "meat_food", "bamboo_food")
                    ),
                )

    def test_avid_forager_discards_before_bonus_forage(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        player.species.append(forager)
        player.hand = [SimpleNamespace(food_value=2)]
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 2)
        self.assertEqual(state.watering_hole_plant, 1)
        self.assertEqual(player.hand, [])
        self.assertEqual(len(state.nature_discard), 1)

    def test_avid_forager_projection_includes_bonus_forage_and_refill(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        player.species.append(forager)
        player.hand = [SimpleNamespace(food_value=2)]
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 1

        projected_food = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )

        self.assertEqual(projected_food, 2)
        self.assertEqual(state.watering_hole_plant, 1)
        self.assertEqual(len(player.hand), 1)
        self.assertEqual(forager.total_food, 0)

    def test_scavenging_triggers_for_both_players_after_a_successful_hunt(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 3
        hunter.add_trait_card(HunterCard(), max_traits=3)
        hunter_scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        hunter_scavenger.population = 4
        hunter_scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        prey_scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        prey_scavenger.size = 4
        prey_scavenger.population = 4
        prey_scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        hunter_player.species.extend([hunter, hunter_scavenger])
        prey_player.species.extend([prey, prey_scavenger])
        state = GameState()
        state.players = [hunter_player, prey_player]

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(hunter.meat_food, 1)
        self.assertEqual(hunter_scavenger.meat_food, 2)
        self.assertEqual(prey_scavenger.meat_food, 2)
        self.assertEqual(prey.population, 1)

    def test_after_hunt_dispatches_scavenging_before_opportunistic(self):
        state = GameState()
        active_species = [Species(solo_card=SoloSpecies(), round_created=1)]
        hunter = Species(solo_card=SoloSpecies(), round_created=1)

        with patch.object(FeedingRules, "_trigger_trait_feeding") as trigger_trait:
            FeedingRules._dispatch_after_hunt(
                active_species,
                hunter,
                1,
                state,
                state.watering_hole_food,
            )

        triggered_traits = [call.args[1] for call in trigger_trait.call_args_list]
        self.assertEqual(
            triggered_traits,
            [SCAVENGING.effect_id, OPPORTUNISTIC.effect_id],
        )

    def test_each_scavenging_copy_triggers_independently(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 3
        hunter.add_trait_card(HunterCard(), max_traits=3)
        scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        scavenger.population = 10
        for _ in range(2):
            scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        scavenger.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        hunter_player.species.append(hunter)
        prey_player.species.extend([prey, scavenger])
        state = GameState()
        state.players = [hunter_player, prey_player]

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(scavenger.meat_food, 8)

    def test_scavenging_food_does_not_exceed_hungry_population(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 3
        hunter.add_trait_card(HunterCard(), max_traits=3)
        scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        scavenger.population = 3
        scavenger.meat_food = 2
        scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        hunter_player.species.extend([hunter, scavenger])
        prey_player.species.append(prey)
        state = GameState()
        state.players = [hunter_player, prey_player]

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(scavenger.meat_food, 3)
        self.assertEqual(scavenger.total_food, scavenger.population)

    def test_scavenging_does_not_trigger_after_forage(self):
        hunter_player = Player(name="Forager")
        other_player = Player(name="Other")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        scavenger.population = 4
        scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        hunter_player.species.append(forager)
        other_player.species.append(scavenger)
        state = GameState()
        state.players = [hunter_player, other_player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(scavenger.meat_food, 0)

    def test_scavenging_does_not_trigger_after_a_failed_hunt(self):
        hunter_player = Player(name="Hungry hunter")
        other_player = Player(name="Other")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 2
        hunter.add_trait_card(HunterCard(), max_traits=3)
        scavenger = Species(solo_card=SoloSpecies(), round_created=1)
        scavenger.size = 4
        scavenger.population = 4
        scavenger.add_trait_card(TraitCard(SCAVENGING), max_traits=3)
        hunter_player.species.append(hunter)
        other_player.species.append(scavenger)
        state = GameState()
        state.players = [hunter_player, other_player]

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(hunter.population, 1)
        self.assertEqual(scavenger.meat_food, 0)

    def test_opportunistic_triggers_for_active_players_species_after_forage(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 4
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(state.watering_hole_plant, 2)
        self.assertEqual(opportunistic_species.meat_food, 2)

    def test_opportunistic_triggers_after_each_avid_forager_forage(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 4
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 2)
        self.assertEqual(opportunistic_species.meat_food, 4)
        self.assertEqual(state.watering_hole_plant, 1)

    def test_folivore_triggers_for_other_species_but_not_the_forager(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(FOLIVORE), max_traits=3)
        folivore = Species(solo_card=SoloSpecies(), round_created=1)
        folivore.population = 2
        folivore.add_trait_card(TraitCard(FOLIVORE), max_traits=3)
        player.species.extend([forager, folivore])
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(folivore.plant_food, 1)

    def test_root_eating_triggers_after_a_forage(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 3
        forager.add_trait_card(TraitCard(ROOT_EATING), max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 5

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 2)
        self.assertEqual(state.watering_hole_plant, 3)

    def test_root_eating_emptying_watering_hole_triggers_tusked(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(ROOT_EATING), max_traits=3)
        tusked = Species(solo_card=SoloSpecies(), round_created=1)
        tusked.population = 2
        tusked.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.extend([forager, tusked])
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 1
        state.watering_hole_bamboo = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(tusked.meat_food, 1)
        self.assertEqual(state.total_watering_hole_food, 0)

    def test_territorial_stored_food_supports_avid_forager_bonus_feeding(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[PLANT] = 2
        forager.add_trait_card(territorial_card, max_traits=3)
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        folivore = Species(solo_card=SoloSpecies(), round_created=1)
        folivore.population = 2
        folivore.add_trait_card(TraitCard(FOLIVORE), max_traits=3)
        player.species.extend([forager, folivore])
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 0

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 2)
        self.assertEqual(territorial_card.stored_food[PLANT], 0)
        self.assertEqual(folivore.plant_food, 2)

    def test_monophagous_territorial_prefers_refillable_bamboo_watering_hole_food(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[BAMBOO] = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(territorial_card, max_traits=3)
        bamboo_card = SimpleNamespace(deck=BAMBOO_GROVE, food_value=3)
        player.hand = [bamboo_card]
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_bamboo = 0
        state.watering_hole_plant = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.bamboo_food, 1)
        self.assertEqual(territorial_card.stored_food[BAMBOO], 2)
        self.assertEqual(state.watering_hole_bamboo, 2)
        self.assertEqual(player.hand, [])

    def test_monophagous_territorial_prefers_plant_watering_hole_food(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[BAMBOO] = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(territorial_card, max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_bamboo = 0
        state.watering_hole_plant = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(territorial_card.stored_food[BAMBOO], 2)

    def test_monophagous_avid_forager_rechecks_watering_hole_before_territorial(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[BAMBOO] = 2
        territorial_card.stored_food[PLANT] = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        forager.add_trait_card(territorial_card, max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_bamboo = 1
        state.watering_hole_plant = 1

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.bamboo_food, 1)
        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(state.watering_hole_bamboo, 0)
        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(territorial_card.stored_food[BAMBOO], 2)
        self.assertEqual(territorial_card.stored_food[PLANT], 2)

    def test_monophagous_avid_projection_rechecks_watering_hole_food_type(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        forager.add_trait_card(TraitCard(TERRITORIAL), max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_bamboo = 1
        state.watering_hole_plant = 1

        projected_gain = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player, BAMBOO),
            BAMBOO,
        )

        self.assertEqual(projected_gain, 2)

    def test_monophagous_territorial_uses_stored_plant_when_bamboo_is_unavailable(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[PLANT] = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(territorial_card, max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]

        projected_gain = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )
        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(projected_gain, 1)
        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(territorial_card.stored_food[PLANT], 1)

    def test_monophagous_territorial_prefers_stored_bamboo_to_stored_plant(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        territorial_card = TraitCard(TERRITORIAL)
        territorial_card.stored_food[PLANT] = 2
        territorial_card.stored_food[BAMBOO] = 2
        forager.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=3)
        forager.add_trait_card(territorial_card, max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.bamboo_food, 1)
        self.assertEqual(territorial_card.stored_food[BAMBOO], 1)
        self.assertEqual(territorial_card.stored_food[PLANT], 2)

    def test_folivore_does_not_trigger_after_a_hunt(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 3
        hunter.add_trait_card(HunterCard(), max_traits=3)
        hunter.add_trait_card(TraitCard(FOLIVORE), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        hunter_player.species.append(hunter)
        prey_player.species.append(prey)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [hunter_player, prey_player]

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(hunter.plant_food, 0)
        self.assertEqual(hunter.meat_food, 1)

    def test_forager_priority_counts_food_from_all_active_player_species(self):
        player = Player(name="Foraging player")
        opportunistic_forager = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_forager.size = 2
        opportunistic_forager.population = 2
        opportunistic_forager.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        other_forager = Species(solo_card=SoloSpecies(), round_created=1)
        other_forager.population = 10
        player.species.extend([opportunistic_forager, other_forager])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 10

        self.assertEqual(
            FeedingRules.choose_species_to_feed(state, player),
            [other_forager, opportunistic_forager],
        )
        self.assertEqual(opportunistic_forager.total_food, 0)
        self.assertEqual(other_forager.total_food, 0)

    def test_forager_priority_counts_each_tusked_trigger(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 2
        tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species.population = 2
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.extend([forager, tusked_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 2

        projected_food = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )

        self.assertEqual(projected_food, 4)
        self.assertEqual(forager.total_food, 0)
        self.assertEqual(tusked_species.total_food, 0)

    def test_forager_priority_values_each_discarded_card_at_three_food(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 2
        tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 2
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, tusked_species, opportunistic_species])
        player.hand = [SimpleNamespace(food_value=1), SimpleNamespace(food_value=4)]
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 1

        projected_food = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )

        self.assertEqual(projected_food, 4)
        self.assertEqual(state.watering_hole_plant, 1)
        self.assertEqual(len(player.hand), 2)
        self.assertEqual(forager.total_food, 0)
        self.assertEqual(tusked_species.total_food, 0)
        self.assertEqual(opportunistic_species.total_food, 0)

    def test_forager_projection_includes_root_eating_for_each_avid_forage(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 10
        for trait in (AVID_FORAGER, MONOPHAGOUS, ROOT_EATING):
            forager.add_trait_card(TraitCard(trait), max_traits=3)
        player.species.append(forager)
        state = GameState(modules=[BAMBOO_GROVE])
        state.players = [player]
        state.watering_hole_plant = 20

        projected_food = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )

        self.assertEqual(projected_food, 6)
        self.assertEqual(state.watering_hole_plant, 20)
        self.assertEqual(forager.total_food, 0)

    def test_each_opportunistic_copy_triggers_independently(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 3
        forager.population = 3
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 10
        for trait in (OPPORTUNISTIC, OPPORTUNISTIC):
            opportunistic_species.add_trait_card(TraitCard(trait), max_traits=3)
        opportunistic_species.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 10

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(forager.plant_food, 3)
        self.assertEqual(state.watering_hole_plant, 7)
        self.assertEqual(opportunistic_species.meat_food, 8)

    def test_opportunistic_food_does_not_exceed_hungry_population(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.population = 2
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 3
        opportunistic_species.meat_food = 2
        for _ in range(2):
            opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(opportunistic_species.meat_food, 3)
        self.assertEqual(opportunistic_species.total_food, opportunistic_species.population)

    def test_opportunistic_does_not_trigger_when_forage_empties_watering_hole(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 3
        forager.population = 3
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 4
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.extend([forager, opportunistic_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(opportunistic_species.meat_food, 0)

    def test_opportunistic_does_not_trigger_after_a_failed_hunt(self):
        player = Player(name="Hungry hunter")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 2
        hunter.add_trait_card(HunterCard(), max_traits=3)
        hunter.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        player.species.append(hunter)
        state = GameState()
        state.players = [player]

        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(hunter.meat_food, 0)
        self.assertEqual(hunter.population, 1)
        self.assertEqual(player.lost_population, 1)

    def test_opportunistic_triggers_after_a_successful_hunt(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 3
        hunter.add_trait_card(HunterCard(), max_traits=3)
        opportunistic_species = Species(solo_card=SoloSpecies(), round_created=1)
        opportunistic_species.population = 4
        opportunistic_species.add_trait_card(HunterCard(), max_traits=3)
        opportunistic_species.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        hunter_player.species.extend([hunter, opportunistic_species])
        prey_player.species.append(prey)
        state = GameState()
        state.players = [hunter_player, prey_player]
        state.watering_hole_plant = 3

        FeedingRules.take_feeding_turn(state, hunter_player, Random(1))

        self.assertEqual(hunter.meat_food, 1)
        self.assertEqual(opportunistic_species.meat_food, 2)
        self.assertEqual(state.watering_hole_plant, 3)
        self.assertEqual(prey.population, 1)

    def test_opportunistic_increases_prey_defense_when_hunted(self):
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.add_trait_card(HunterCard(), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.add_trait_card(TraitCard(OPPORTUNISTIC), max_traits=3)

        self.assertFalse(FeedingRules.is_valid_target(prey, hunter))

        prey.remove_trait_card(prey.trait_cards[0])
        self.assertTrue(FeedingRules.is_valid_target(prey, hunter))

    def test_clawed_increases_forage_yield_by_two_per_trait(self):
        for clawed_count, expected_food in ((0, 2), (1, 4), (2, 6)):
            with self.subTest(clawed_count=clawed_count):
                forager = Species(solo_card=SoloSpecies(), round_created=1)
                forager.size = 2
                forager.population = 10
                for _ in range(clawed_count):
                    forager.add_trait_card(TraitCard(CLAWED), max_traits=3)

                self.assertEqual(
                    FeedingRules.food_taken_in_one_forage(forager, 10),
                    expected_food,
                )

    def test_clawed_forage_is_limited_by_hunger_and_available_food(self):
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 5
        forager.plant_food = 3
        forager.add_trait_card(TraitCard(CLAWED), max_traits=3)

        self.assertEqual(
            FeedingRules.food_taken_in_one_forage(forager, 10),
            2,
        )
        forager.plant_food = 0
        self.assertEqual(
            FeedingRules.food_taken_in_one_forage(forager, 3),
            3,
        )

    def test_social_adds_food_when_foraging_subject_to_hunger_and_source(self):
        cases = (
            (5, 0, 10, 3),
            (10, 0, 1, 1),
            (2, 1, 10, 1),
        )
        for population, existing_food, available_plants, expected_eaten in cases:
            with self.subTest(
                population=population,
                existing_food=existing_food,
                available_plants=available_plants,
            ):
                forager = Species(solo_card=SoloSpecies(), round_created=1)
                forager.population = population
                forager.plant_food = existing_food
                forager.add_trait_card(TraitCard(SOCIAL), max_traits=3)
                state = GameState()
                state.watering_hole_plant = available_plants

                FeedingRules.forage(state, forager)

                self.assertEqual(forager.plant_food - existing_food, expected_eaten)
                self.assertEqual(
                    state.watering_hole_plant,
                    available_plants - expected_eaten,
                )

    def test_social_adds_food_when_hunting(self):
        hunter_player = Player(name="Hunter")
        prey_player = Player(name="Prey")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 5
        hunter.add_trait_card(HunterCard(), max_traits=3)
        hunter.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.size = 1
        prey.population = 2
        hunter_player.species.append(hunter)
        prey_player.species.append(prey)
        state = GameState()
        state.players = [hunter_player, prey_player]

        self.assertTrue(FeedingRules.hunt(state, hunter_player, hunter))

        self.assertEqual(hunter.meat_food, 3)

    def test_social_food_bonus_stacks_per_trait(self):
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 10
        species.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        species.add_trait_card(TraitCard(SOCIAL), max_traits=3)

        food_eaten = FeedingRules.eat(species, "meat_food", 1)

        self.assertEqual(food_eaten, 5)
        self.assertEqual(species.meat_food, 5)

    def test_tusked_triggers_only_when_watering_hole_transitions_to_empty(self):
        player = Player(name="Tusked player")
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 5
        species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.append(species)
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 3

        FeedingRules.remove_watering_hole_food(state, 2, "plant_food")
        self.assertEqual(state.watering_hole_plant, 1)
        self.assertEqual(species.meat_food, 0)

        FeedingRules.remove_watering_hole_food(state, 1, "plant_food")
        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(species.meat_food, 1)

        FeedingRules.remove_watering_hole_food(state, 1, "plant_food")
        self.assertEqual(species.meat_food, 1)

    def test_tusked_does_not_trigger_for_zero_removal_or_empty_hole(self):
        player = Player(name="Tusked player")
        species = Species(solo_card=SoloSpecies(), round_created=1)
        species.population = 5
        species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.append(species)
        state = GameState()
        state.players = [player]

        FeedingRules.remove_watering_hole_food(state, 0, "plant_food")
        self.assertEqual(species.meat_food, 0)

        state.watering_hole_plant = 2
        FeedingRules.remove_watering_hole_food(state, 0, "plant_food")
        self.assertEqual(state.watering_hole_plant, 2)
        self.assertEqual(species.meat_food, 0)

    def test_forage_triggers_tusked_when_it_removes_the_last_plant(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species.population = 2
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.extend([forager, tusked_species])
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 1

        FeedingRules.forage(state, forager)

        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(forager.plant_food, 1)
        self.assertEqual(tusked_species.meat_food, 1)

    def test_avid_forager_can_trigger_tusked_again_after_refilling(self):
        player = Player(name="Foraging player")
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 7
        forager.add_trait_card(TraitCard(AVID_FORAGER), max_traits=3)
        forager.add_trait_card(TraitCard(CLAWED), max_traits=3)
        tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species.population = 3
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        player.species.extend([forager, tusked_species])
        player.hand = [SimpleNamespace(deck="nature", food_value=3)]
        state = GameState()
        state.players = [player]
        state.watering_hole_plant = 4

        projected_food = FeedingRules._projected_food_gain_from_forage(
            state,
            player,
            forager,
            FeedingRules.get_available_food(state, player),
        )
        FeedingRules.take_feeding_turn(state, player, Random(1))

        self.assertEqual(projected_food, 9)
        self.assertEqual(forager.plant_food, 7)
        self.assertEqual(tusked_species.meat_food, 2)
        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(player.hand, [])

    def test_tusked_copies_and_social_trigger_for_all_players(self):
        first_player = Player(name="First")
        second_player = Player(name="Second")
        tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        tusked_species.population = 10
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        tusked_species.add_trait_card(TraitCard(SOCIAL), max_traits=3)
        other_tusked_species = Species(solo_card=SoloSpecies(), round_created=1)
        other_tusked_species.population = 3
        other_tusked_species.meat_food = 2
        other_tusked_species.add_trait_card(TraitCard(TUSKED), max_traits=3)
        first_player.species.append(tusked_species)
        second_player.species.append(other_tusked_species)
        state = GameState()
        state.players = [first_player, second_player]
        state.watering_hole_plant = 1

        FeedingRules.remove_watering_hole_food(state, 5, "plant_food")

        self.assertEqual(state.watering_hole_plant, 0)
        self.assertEqual(tusked_species.meat_food, 6)
        self.assertEqual(other_tusked_species.meat_food, 3)

    def test_forage_yield_estimate_matches_eating_with_social_and_clawed(self):
        forager = Species(solo_card=SoloSpecies(), round_created=1)
        forager.size = 2
        forager.population = 8
        forager.add_trait_card(TraitCard(CLAWED), max_traits=3)
        forager.add_trait_card(TraitCard(SOCIAL), max_traits=3)

        estimated_food = FeedingRules.food_taken_in_one_forage(forager, 5)
        actual_food = FeedingRules.eat(
            forager,
            "plant_food",
            forager.forage_value,
            available_from_source=5,
        )

        self.assertEqual(estimated_food, 5)
        self.assertEqual(actual_food, estimated_food)
        self.assertEqual(forager.plant_food, estimated_food)

    def test_fast_only_prevents_hunting_species_with_more_fast_traits(self):
        for fast_prey_count, expected_validity in ((0, True), (1, True), (2, False)):
            with self.subTest(fast_prey_count=fast_prey_count):
                hunter = Species(solo_card=SoloSpecies(), round_created=1)
                prey = Species(solo_card=SoloSpecies(), round_created=1)
                hunter.add_trait_card(TraitCard(FAST), max_traits=3)
                for _ in range(fast_prey_count):
                    prey.add_trait_card(TraitCard(FAST), max_traits=3)

                self.assertEqual(
                    FeedingRules.is_valid_target(prey, hunter),
                    expected_validity,
                )

    def test_hunt_targets_use_trait_adjusted_attack_and_defense_values(self):
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.size = 2
        prey.size = 3
        hunter.add_trait_card(TraitCard(CLAWED), max_traits=3)
        prey.add_trait_card(TraitCard(PLATED), max_traits=3)
        state = GameState()
        state.players = [Player(name="Hunter owner"), Player(name="Prey owner")]
        state.players[0].species.append(hunter)
        state.players[1].species.append(prey)

        self.assertEqual(FeedingRules.find_valid_targets(state, hunter), [])

        prey.remove_trait_card(prey.trait_cards[0])
        self.assertEqual(FeedingRules.find_valid_targets(state, hunter), [prey])

    def test_hunting_own_prey_does_not_kill_hunter_population(self):
        player = Player(name="Hunter owner")
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.size = 2
        hunter.population = 2
        hunter.add_trait_card(HunterCard(), max_traits=3)
        player.species.extend([prey, hunter])
        state = GameState()
        state.players = [player]

        result = FeedingRules.hunt(state, player, hunter)

        self.assertTrue(result)
        self.assertNotIn(prey, player.species)
        self.assertEqual(hunter.population, 2)
        self.assertEqual(player.lost_population, 1)

    def test_hunt_attributes_prey_death_and_extinction_to_prey_owner(self):
        prey_owner = Player(name="Prey owner")
        hunter_owner = Player(name="Hunter owner")
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 1
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.size = 2
        hunter.population = 1
        hunter.add_trait_card(HunterCard(), max_traits=3)
        prey_owner.species.append(prey)
        hunter_owner.species.append(hunter)
        state = GameState()
        state.players = [prey_owner, hunter_owner]

        result = FeedingRules.hunt(state, hunter_owner, hunter)

        self.assertTrue(result)
        self.assertNotIn(prey, prey_owner.species)
        self.assertEqual(prey_owner.lost_population, 1)
        self.assertEqual(prey_owner.extinct_size, prey.size)
        self.assertEqual(hunter_owner.lost_population, 0)

    def test_each_horned_trait_kills_hunter_population_equal_to_prey_size(self):
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.size = 3
        prey.add_trait_card(TraitCard(HORNED), max_traits=3)
        prey.add_trait_card(TraitCard(HORNED), max_traits=3)
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 10

        self.assertEqual(FeedingRules.hunter_loss_caused_by_prey(prey, hunter), 6)

    def test_horned_losses_are_capped_at_hunter_population(self):
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.size = 3
        prey.add_trait_card(TraitCard(HORNED), max_traits=3)
        prey.add_trait_card(TraitCard(HORNED), max_traits=3)
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.population = 4

        self.assertEqual(FeedingRules.hunter_loss_caused_by_prey(prey, hunter), 4)

    def test_horned_extinction_does_not_prevent_prey_from_being_killed(self):
        prey_owner = Player(name="Prey owner")
        hunter_owner = Player(name="Hunter owner")
        prey = Species(solo_card=SoloSpecies(), round_created=1)
        prey.population = 2
        prey.size = 2
        prey.add_trait_card(TraitCard(HORNED), max_traits=3)
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        hunter.size = 2
        hunter.population = 1
        hunter.add_trait_card(HunterCard(), max_traits=3)
        prey_owner.species.append(prey)
        hunter_owner.species.append(hunter)
        state = GameState()
        state.players = [prey_owner, hunter_owner]

        self.assertTrue(FeedingRules.hunt(state, hunter_owner, hunter))

        self.assertIn(prey, prey_owner.species)
        self.assertEqual(prey.population, 1)
        self.assertEqual(prey_owner.lost_population, 1)
        self.assertNotIn(hunter, hunter_owner.species)
        self.assertEqual(hunter_owner.lost_population, 1)

    def test_sort_preys_prioritizes_opponents_size_then_age(self):
        own_old_large = SimpleNamespace(size=3, round_created=1)
        own_new_small = SimpleNamespace(size=1, round_created=2)
        opponent_young_small = SimpleNamespace(size=1, round_created=3)
        opponent_old_large = SimpleNamespace(size=2, round_created=1)
        player = SimpleNamespace(species=[own_old_large, own_new_small])

        sorted_preys = FeedingRules.sort_preys(
            player,
            [
                (own_old_large, 1),
                (own_new_small, 1),
                (opponent_old_large, 0),
                (opponent_young_small, 0),
            ],
        )

        self.assertEqual(
            sorted_preys,
            [
                (opponent_young_small, 0),
                (opponent_old_large, 0),
                (own_new_small, 1),
                (own_old_large, 1),
            ],
        )

    def test_count_own_losses_keeps_loss_with_selected_prey(self):
        own_prey = Species(solo_card=SoloSpecies(), round_created=1)
        opponent_prey = Species(solo_card=SoloSpecies(), round_created=1)
        player = Player(name="Hunter owner")
        player.species.append(own_prey)

        least_dangerous_preys = FeedingRules.count_own_losses(
            Species(solo_card=SoloSpecies(), round_created=1),
            [own_prey, opponent_prey],
            player,
        )

        self.assertEqual(least_dangerous_preys, [(opponent_prey, 0)])

    def test_prey_selection_minimizes_own_prey_and_hunter_losses(self):
        player = Player(name="Hunter owner")
        hunter = Species(solo_card=SoloSpecies(), round_created=1)
        own_prey = Species(solo_card=SoloSpecies(), round_created=1)
        opponent_prey = Species(solo_card=SoloSpecies(), round_created=1)
        player.species.extend([hunter, own_prey])

        def hunter_loss_caused_by_prey(prey, _):
            return 2 if prey is opponent_prey else 0

        with patch.object(
            FeedingRules,
            "hunter_loss_caused_by_prey",
            side_effect=hunter_loss_caused_by_prey,
        ):
            least_dangerous_preys = FeedingRules.count_own_losses(
                hunter,
                [opponent_prey, own_prey],
                player,
            )

        self.assertEqual(least_dangerous_preys, [(own_prey, 1)])

if __name__ == "__main__":
    unittest.main()
