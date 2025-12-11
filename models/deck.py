"""Deck model and management."""
import os
from typing import List, Dict, Any
from .card import Card


class Deck:
    """Represents a Magic: The Gathering deck."""

    def __init__(self, name: str, cards: List[Card] = None, output_dir: str = "outputs"):
        self.name = name
        self.cards = cards if cards is not None else []
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def add_card(self, card: Card):
        """Add a card to the deck."""
        self.cards.append(card)

    def get_all_cards_flat(self) -> List[Card]:
        """Get a flat list of all cards including duplicates based on qty."""
        flat_list = []
        for card in self.cards:
            flat_list.extend([card] * card.qty)
        return flat_list

    def get_lands(self) -> List[Card]:
        """Get all land cards in the deck."""
        return [card for card in self.cards if card.is_land()]

    def get_mana_sources(self) -> List[Card]:
        """Get all cards that can produce mana (lands, rocks, creatures)."""
        mana_sources = []
        for card in self.cards:
            if card.produces_mana(1) > 0 or card.is_land():
                mana_sources.append(card)
        return mana_sources

    def get_card_count(self) -> int:
        """Get total number of cards in deck."""
        return sum(card.qty for card in self.cards)

    def get_cards_by_type(self, card_type: str) -> List[Card]:
        """Get all cards of a specific type."""
        return [card for card in self.cards if card_type in card.type_line]

    def get_output_path(self, filename: str = None) -> str:
        """Get output path for this deck's files."""
        if filename is None:
            filename = f"{self.name}_mana-curve.png"
        return os.path.join(self.output_dir, filename)

    def to_dict(self) -> Dict[str, Any]:
        """Convert deck to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "cards": [card.to_dict() for card in self.cards]
        }

    def __len__(self):
        return self.get_card_count()

    def __repr__(self):
        return f"Deck(name='{self.name}', cards={len(self.cards)}, total={self.get_card_count()})"

