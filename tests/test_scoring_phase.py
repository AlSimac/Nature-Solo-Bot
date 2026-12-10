import unittest
from unittest.mock import patch

from src.nature_solo_bot.analysis.game_logger import GameLogger
from src.nature_solo_bot.const import BAMBOO, MEAT, PLANT
from src.nature_solo_bot.engine.game_engine import GameEngine
from src.nature_solo_bot.game.model.card import Card
from src.nature_solo_bot.game.model.hunter_card import HunterCard
from src.nature_solo_bot.game.model.modules import BAMBOO_GROVE
from src.nature_solo_bot.game.model.player import Player
from src.nature_solo_bot.game.model.solo_species import SoloSpecies
from src.nature_solo_bot.game.model.species import Species, TreeColor
from src.nature_solo_bot.game.model.state import GamePhase, GameState
from src.nature_solo_bot.game.model.trait_card import TraitCard
from src.nature_solo_bot.game.model.trait_cards import LONG_DIGESTION, MONOPHAGOUS
from src.nature_solo_bot.game.rules.scoring import ScoringRules


class ScoringPhaseTest(unittest.TestCase):
    def _create_engine_with_players(
        self, current_round: int = 1, modules: list[str] | None = None
    ):
        engine = GameEngine(seed=42)
        state = GameState(modules=modules)
        state.current_round = current_round
        state.first_player_index = 0
        state.players = [Player(name="Rani"), Player(name="Radwin")]
        engine.state = state
        return engine, state

    def test_scores_food_for_both_players_and_clears_species_food(self):
        engine, state = self._create_engine_with_players()
        rani_species = Species(SoloSpecies(), round_created=1)
        rani_species.plant_food = 2
        rani_species.meat_food = 1
        radwin_species = Species(SoloSpecies(), round_created=1)
        radwin_species.plant_food = 1
        state.players[0].species.append(rani_species)
        state.players[1].species.append(radwin_species)
        state.players[0].passing = True
        state.players[1].passing = True
        state.watering_hole_plant = 4

        engine.run_scoring_phase()

        self.assertEqual([player.score for player in state.players], [3, 1])
        self.assertEqual(
            [
                (species.plant_food, species.meat_food)
                for player in state.players
                for species in player.species
            ],
            [(0, 0), (0, 0)],
        )
        self.assertTrue(all(not player.passing for player in state.players))
        self.assertEqual(state.watering_hole_plant, 4)
        self.assertIs(state.current_phase, GamePhase.SCORING)

    def test_lost_population_switches_tree_and_discards_selected_nature_trait(self):
        engine, state = self._create_engine_with_players(current_round=2)
        player = state.players[0]
        species = Species(SoloSpecies(), round_created=1)
        cards = Card.init_trait_decks()[:2]
        for card in cards:
            self.assertTrue(species.add_trait_card(card, max_traits=state.max_traits))
        species.lost_population = 1
        player.species.append(species)

        with patch.object(engine.rng, "choice", return_value=cards[1]):
            engine.run_scoring_phase()

        self.assertIs(species.tree_color, TreeColor.BLUE)
        self.assertEqual(species.trait_cards, [cards[0]])
        self.assertEqual(state.nature_discard, [cards[1]])
        self.assertEqual(species.lost_population, 0)

    def test_discarding_hunter_trait_turns_species_into_forager_without_nature_discard(self):
        engine, state = self._create_engine_with_players(current_round=2)
        player = state.players[0]
        species = Species(SoloSpecies(), round_created=1)
        nature_card = Card.init_trait_decks()[0]
        hunter_card = HunterCard()
        self.assertTrue(species.add_trait_card(nature_card, max_traits=state.max_traits))
        self.assertTrue(species.add_trait_card(hunter_card, max_traits=state.max_traits))
        species.lost_population = 1
        player.species.append(species)

        with patch.object(engine.rng, "choice", return_value=hunter_card):
            engine.run_scoring_phase()

        self.assertFalse(species.is_hunter)
        self.assertEqual(species.trait_cards, [nature_card])
        self.assertEqual(state.nature_discard, [])
        self.assertEqual(species.lost_population, 0)

    def test_lost_population_discards_module_trait_to_its_module_pile(self):
        engine, state = self._create_engine_with_players(
            current_round=2,
            modules=[BAMBOO_GROVE],
        )
        module_card = Card.init_trait_decks(module=BAMBOO_GROVE)[0]
        species = Species(SoloSpecies(), round_created=1)
        self.assertTrue(species.add_trait_card(module_card, max_traits=state.max_traits))
        species.lost_population = 1
        state.players[0].species.append(species)

        with patch.object(engine.rng, "choice", return_value=module_card):
            engine.run_scoring_phase()

        self.assertEqual(state.nature_discard, [])
        self.assertEqual(state.module_decks[BAMBOO_GROVE].discard, [module_card])
        self.assertEqual(species.trait_cards, [])

    def test_lost_population_without_traits_does_not_fail(self):
        engine, state = self._create_engine_with_players(current_round=2)
        species = Species(SoloSpecies(), round_created=1)
        species.lost_population = 1
        state.players[0].species.append(species)

        engine.run_scoring_phase()

        self.assertIs(species.tree_color, TreeColor.BLUE)
        self.assertEqual(species.lost_population, 0)
        self.assertEqual(species.trait_cards, [])

    def test_final_round_awards_two_points_per_surviving_species(self):
        engine, state = self._create_engine_with_players(current_round=4)
        for player, species_count in zip(state.players, (2, 1)):
            for _ in range(species_count):
                player.species.append(Species(SoloSpecies(), round_created=1))

        engine.run_scoring_phase()

        self.assertEqual([player.score for player in state.players], [4, 2])

    def test_long_digestion_stores_bamboo_and_scores_it_at_game_end(self):
        engine, state = self._create_engine_with_players(
            modules=[BAMBOO_GROVE],
        )
        long_digestion = next(
            card
            for card in Card.init_trait_decks(promo=True, module=BAMBOO_GROVE)
            if card.trait.effect_id == LONG_DIGESTION.effect_id
        )
        species = Species(SoloSpecies(), round_created=1)
        species.add_trait_card(long_digestion, max_traits=state.max_traits)
        species.bamboo_food = 2
        state.players[0].species.append(species)

        ScoringRules.score_round(state, engine.rng)

        self.assertEqual(long_digestion.stored_food[BAMBOO], 2)
        self.assertEqual(species.bamboo_food, 0)
        self.assertEqual(state.players[0].score, 0)

        state.current_round = state.total_rounds
        species.bamboo_food = 3
        species.plant_food = 2
        species.meat_food = 1
        ScoringRules.score_round(state, engine.rng)

        self.assertEqual(long_digestion.stored_food[BAMBOO], 5)
        self.assertEqual(long_digestion.stored_food[PLANT], 0)
        self.assertEqual(long_digestion.stored_food[MEAT], 0)
        self.assertEqual(state.players[0].score, 10)

    def test_long_digestion_food_is_lost_if_trait_is_discarded_at_game_end(self):
        engine, state = self._create_engine_with_players(
            current_round=4,
            modules=[BAMBOO_GROVE],
        )
        long_digestion = next(
            card
            for card in Card.init_trait_decks(promo=True, module=BAMBOO_GROVE)
            if card.trait.effect_id == LONG_DIGESTION.effect_id
        )
        species = Species(SoloSpecies(), round_created=1)
        species.add_trait_card(long_digestion, max_traits=state.max_traits)
        species.bamboo_food = 2
        species.lost_population = 1
        state.players[0].species.append(species)

        with patch.object(engine.rng, "choice", return_value=long_digestion):
            engine.run_scoring_phase()

        self.assertEqual(long_digestion.stored_food[BAMBOO], 0)
        self.assertNotIn(long_digestion, species.trait_cards)
        self.assertEqual(state.players[0].score, 2)

    def test_logger_reports_only_food_scored_after_bamboo_rules(self):
        engine, state = self._create_engine_with_players(modules=[BAMBOO_GROVE])
        monophagous = Species(SoloSpecies(), round_created=1)
        monophagous.add_trait_card(TraitCard(MONOPHAGOUS), max_traits=state.max_traits)
        monophagous.plant_food = 2
        monophagous.meat_food = 1
        monophagous.bamboo_food = 3
        regular = Species(SoloSpecies(), round_created=1)
        regular.plant_food = 2
        regular.meat_food = 1
        regular.bamboo_food = 3
        state.players[0].species.extend([monophagous, regular])

        logger = GameLogger()
        logger._state = state
        logger._original_scoring = lambda: ScoringRules.score_round(state, engine.rng)
        logger.species_ids = {monophagous: "S1", regular: "S2"}

        logger._trace_scoring()

        self.assertIn("    S1 scored food: 0 plant, 0 meat, 3 bamboo", logger.lines)
        self.assertIn("    S2 scored food: 2 plant, 1 meat, 0 bamboo", logger.lines)
        self.assertEqual(state.players[0].score, 6)


if __name__ == "__main__":
    unittest.main()
