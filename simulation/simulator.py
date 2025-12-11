"""Mana curve simulation."""
import random
from typing import Dict, List
from models import Deck, GameState
from models.card import ManaRock, ManaCreature, RampSpell


class ManaSimulator:
    """Simulates drawing cards and tracking mana availability over turns."""

    def __init__(self, deck: Deck):
        self.deck = deck

    def simulate_game(self, max_turn: int = 10) -> Dict[int, int]:
        """Simulate a single game and track maximum mana production each turn.

        Args:
            max_turn: Maximum number of turns to simulate

        Returns:
            Dictionary mapping turn number to maximum mana production capacity
        """
        # Create flat list of cards (with duplicates for qty)
        deck_list = self.deck.get_all_cards_flat()
        random.shuffle(deck_list)

        # Create game state
        game = GameState(deck_list, hand_size=7)

        mana_by_turn = {}

        for turn in range(1, max_turn + 1):
            game.start_turn()

            # Play land first (always do this if possible)
            lands_in_hand = game.get_lands_in_hand()
            if lands_in_hand:
                # Sort by enters tapped (play untapped lands first)
                lands_in_hand.sort(key=lambda l: l.enters_tapped())
                game.play_land(lands_in_hand[0])

            # Use available mana to play ramp/rocks/creatures
            self.play_mana_acceleration(game)

            # Record total mana production capacity at END of turn
            # This includes all permanents on battlefield that can produce mana
            # Even if we spent mana this turn, this shows our maximum capacity
            mana_by_turn[turn] = game.get_total_mana_production()

        return mana_by_turn

    def play_mana_acceleration(self, game: GameState):
        """Intelligently play mana acceleration cards."""
        # Priority order:
        # 1. Ramp spells (they get more lands)
        # 2. Cheap mana rocks (CMC 0-2)
        # 3. Mana creatures (CMC 1-2)
        # 4. Expensive mana rocks (CMC 3+)

        while True:
            played_something = False

            # Try to cast ramp spells first
            ramp_spells = game.get_ramp_spells_in_hand()
            if ramp_spells:
                # Sort by CMC (cast cheapest first)
                ramp_spells.sort(key=lambda c: c.cmc)
                for spell in ramp_spells:
                    if game.can_cast(spell):
                        game.cast_spell(spell)
                        played_something = True
                        break

            # Try to play cheap mana rocks
            if not played_something:
                mana_rocks = game.get_mana_rocks_in_hand()
                cheap_rocks = [r for r in mana_rocks if r.cmc <= 2]
                if cheap_rocks:
                    cheap_rocks.sort(key=lambda c: c.cmc)
                    for rock in cheap_rocks:
                        if game.can_cast(rock):
                            game.play_permanent(rock)
                            played_something = True
                            break

            # Try to play mana creatures
            if not played_something:
                mana_creatures = game.get_mana_creatures_in_hand()
                cheap_creatures = [c for c in mana_creatures if c.cmc <= 2]
                if cheap_creatures:
                    cheap_creatures.sort(key=lambda c: c.cmc)
                    for creature in cheap_creatures:
                        if game.can_cast(creature):
                            game.play_permanent(creature)
                            played_something = True
                            break

            # Try expensive mana rocks as last resort
            if not played_something:
                mana_rocks = game.get_mana_rocks_in_hand()
                expensive_rocks = [r for r in mana_rocks if r.cmc > 2]
                if expensive_rocks:
                    expensive_rocks.sort(key=lambda c: c.cmc)
                    for rock in expensive_rocks:
                        if game.can_cast(rock):
                            game.play_permanent(rock)
                            played_something = True
                            break

            # If we didn't play anything, we're done
            if not played_something:
                break

    def run_simulations(self, num_simulations: int = 10000, max_turn: int = 10) -> Dict[int, List[int]]:
        """Run multiple simulations and collect results.

        Args:
            num_simulations: Number of games to simulate
            max_turn: Maximum number of turns per game

        Returns:
            Dictionary mapping turn number to list of mana values
        """
        results = {turn: [] for turn in range(1, max_turn + 1)}

        for i in range(num_simulations):
            if (i + 1) % 1000 == 0:
                print(f"  Simulation {i + 1}/{num_simulations}...")

            game_result = self.simulate_game(max_turn)

            for turn, mana in game_result.items():
                results[turn].append(mana)

        return results

