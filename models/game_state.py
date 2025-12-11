"""Game state for simulation."""
from typing import List, Set
from .card import Card, ManaRock, ManaCreature, RampSpell


class GameState:
    """Represents the state of a game during simulation."""

    def __init__(self, library: List[Card], hand_size: int = 7):
        self.library = library.copy()
        self.hand: List[Card] = []
        self.battlefield: List[Card] = []
        self.graveyard: List[Card] = []

        # Track which permanents entered this turn (for summoning sickness)
        self.entered_this_turn: Set[Card] = set()

        # Track available mana (floating mana pool)
        self.available_mana = 0
        self.lands_played_this_turn = 0
        self.max_lands_per_turn = 1

        self.current_turn = 0

        # Draw starting hand
        self.draw_cards(hand_size)

    def draw_cards(self, count: int = 1):
        """Draw cards from library to hand."""
        for _ in range(count):
            if self.library:
                card = self.library.pop(0)
                self.hand.append(card)

    def play_land(self, land: Card) -> bool:
        """Play a land from hand to battlefield.

        For conditional lands, checks the battlefield state before entering.
        """
        if self.lands_played_this_turn >= self.max_lands_per_turn:
            return False

        if land in self.hand and land.is_land():
            self.hand.remove(land)

            # For conditional lands, check if they enter untapped
            from .card import ConditionalLand
            if isinstance(land, ConditionalLand):
                # Get current lands on battlefield (before adding this one)
                battlefield_lands = [card for card in self.battlefield if card.is_land()]
                # Check condition and store the result
                land._enters_untapped_this_time = land.check_enters_untapped(battlefield_lands)

            self.battlefield.append(land)
            self.entered_this_turn.add(land)
            self.lands_played_this_turn += 1
            return True
        return False

    def can_cast(self, card: Card) -> bool:
        """Check if we have enough mana to cast a card."""
        return self.available_mana >= card.cmc

    def cast_spell(self, card: Card) -> bool:
        """Cast a spell from hand (instant/sorcery)."""
        if not self.can_cast(card) or card not in self.hand:
            return False

        self.hand.remove(card)
        self.available_mana -= card.cmc

        # Handle ramp spells
        if isinstance(card, RampSpell):
            self.resolve_ramp_spell(card)

        # Spell goes to graveyard
        self.graveyard.append(card)
        return True

    def play_permanent(self, card: Card) -> bool:
        """Play a permanent (creature, artifact, etc.) from hand."""
        if not self.can_cast(card) or card not in self.hand:
            return False

        self.hand.remove(card)
        self.battlefield.append(card)
        self.entered_this_turn.add(card)
        self.available_mana -= card.cmc
        return True

    def resolve_ramp_spell(self, ramp_spell: RampSpell):
        """Resolve a ramp spell by fetching lands from library."""
        lands_found = 0
        lands_to_get = ramp_spell.lands_to_battlefield + ramp_spell.lands_to_hand

        # Search library for basic lands
        for card in self.library[:]:
            if card.is_land() and lands_found < lands_to_get:
                self.library.remove(card)

                # Put lands to battlefield or hand based on spell
                if lands_found < ramp_spell.lands_to_battlefield:
                    self.battlefield.append(card)
                    self.entered_this_turn.add(card)

                    # Mark if this land should enter tapped
                    if ramp_spell.lands_enter_tapped:
                        card._temporary_enters_tapped = True
                else:
                    self.hand.append(card)

                lands_found += 1

    def start_turn(self):
        """Start a new turn."""
        self.current_turn += 1
        self.lands_played_this_turn = 0
        self.entered_this_turn.clear()
        self.untap()
        self.draw_cards(1)

    def untap(self):
        """Untap all permanents and calculate available mana."""
        self.available_mana = 0

        for permanent in self.battlefield:
            # Skip if it entered this turn and has summoning sickness
            if permanent in self.entered_this_turn and permanent.enters_tapped():
                continue

            # Add mana from this permanent
            self.available_mana += permanent.produces_mana(self.current_turn)

    def get_lands_in_hand(self) -> List[Card]:
        """Get all lands currently in hand."""
        return [card for card in self.hand if card.is_land()]

    def get_mana_rocks_in_hand(self) -> List[Card]:
        """Get all mana rocks currently in hand."""
        return [card for card in self.hand if isinstance(card, ManaRock)]

    def get_mana_creatures_in_hand(self) -> List[Card]:
        """Get all mana creatures currently in hand."""
        return [card for card in self.hand if isinstance(card, ManaCreature)]

    def get_ramp_spells_in_hand(self) -> List[Card]:
        """Get all ramp spells currently in hand."""
        return [card for card in self.hand if isinstance(card, RampSpell)]

    def get_lands_on_battlefield(self) -> List[Card]:
        """Get all lands on the battlefield."""
        return [card for card in self.battlefield if card.is_land()]

    def get_mana_available(self) -> int:
        """Get currently available mana (floating mana pool)."""
        return int(self.available_mana)

    def get_total_mana_production(self) -> int:
        """Get total mana production capacity from all permanents.

        This represents the maximum mana you can produce this turn,
        regardless of how much you've already spent.
        """
        total = 0
        for permanent in self.battlefield:
            # Skip if it entered this turn and has summoning sickness/enters tapped
            if permanent in self.entered_this_turn and permanent.enters_tapped():
                continue

            # Add mana production from this permanent
            total += permanent.produces_mana(self.current_turn)

        return int(total)

