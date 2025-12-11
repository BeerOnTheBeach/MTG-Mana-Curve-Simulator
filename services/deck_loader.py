"""Deck loading and caching functionality."""
import os
import json
import scrython
from typing import List, Dict, Any, Optional
from models import Deck
from .card_classifier import CardClassifier


class DeckLoader:
    """Handles loading decks from files and caching to JSON."""

    def __init__(self, input_dir: str = "inputs", output_dir: str = "decks"):
        self.input_dir = input_dir
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def parse_decklist(self, filepath: str) -> List[Dict[str, Any]]:
        """Parse a Moxfield-export decklist file.

        Args:
            filepath: Path to the decklist file

        Returns:
            List of dictionaries with 'name' and 'qty' keys
        """
        cards = []
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue

                parts = line.split(" ", 1)
                if len(parts) != 2:
                    continue

                try:
                    qty = int(parts[0])
                    name = parts[1].strip()
                except ValueError:
                    continue

                cards.append({"name": name, "qty": qty})
        return cards

    def parse_decklist_string(self, decklist_text: str) -> List[Dict[str, Any]]:
        """Parse a decklist from a string.

        Args:
            decklist_text: Decklist as string (format: "qty cardname" per line)

        Returns:
            List of dictionaries with 'name' and 'qty' keys
        """
        cards = []
        for line in decklist_text.split('\n'):
            line = line.strip()
            if not line or line.startswith('#'):
                continue

            parts = line.split(" ", 1)
            if len(parts) != 2:
                continue

            try:
                qty = int(parts[0])
                name = parts[1].strip()
            except ValueError:
                continue

            cards.append({"name": name, "qty": qty})
        return cards

    def fetch_card_data(self, name: str) -> Optional[Dict[str, Any]]:
        """Fetch card data from Scryfall API.

        Args:
            name: Card name to search for

        Returns:
            Dictionary with card data, or None if not found
        """
        try:
            card = scrython.cards.Named(fuzzy=name)
            print(f"✔ Found: {card.name}")

            return {
                "name": card.name,
                "mana_cost": card.mana_cost,
                "cmc": card.cmc,
                "colors": card.colors,
                "type": card.type_line,
                "oracle_text": card.oracle_text,
                "scryfall_uri": card.scryfall_uri,
            }

        except Exception as e:
            print(f"⚠️ Could not fetch '{name}' → {e}")
            return None

    def load_from_cache(self, deck_name: str) -> Optional[Deck]:
        """Load a deck from cached JSON file.

        Args:
            deck_name: Name of the deck

        Returns:
            Deck object, or None if cache doesn't exist
        """
        json_path = os.path.join(self.output_dir, f"{deck_name}.json")

        if not os.path.exists(json_path):
            return None

        try:
            print(f"📦 Loading cached deck: {json_path}")
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            deck = Deck(deck_name)
            for card_data in data:
                try:
                    card = CardClassifier.classify(card_data)
                    deck.add_card(card)
                except Exception as e:
                    print(f"⚠️ Warning: Could not classify card {card_data.get('name', 'UNKNOWN')}: {e}")
                    # Continue loading other cards

            return deck
        except Exception as e:
            print(f"❌ Error loading cache {json_path}: {e}")
            import traceback
            traceback.print_exc()
            return None

    def save_to_cache(self, deck: Deck):
        """Save a deck to JSON cache.

        Args:
            deck: Deck object to save
        """
        json_path = os.path.join(self.output_dir, f"{deck.name}.json")

        print(f"💾 Saving deck to {json_path}")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump([card.to_dict() for card in deck.cards], f, indent=2)

    def load_or_fetch_deck(self, deck_name: str, cards_list: List[Dict[str, Any]] = None) -> Deck:
        """Load deck from cache or fetch from Scryfall if needed.

        Args:
            deck_name: Name of the deck
            cards_list: Optional list of card entries with 'name' and 'qty'

        Returns:
            Deck object
        """
        # Try to load from cache first
        deck = self.load_from_cache(deck_name)
        if deck is not None:
            return deck

        # Fetch from Scryfall
        if cards_list is None:
            raise ValueError("cards_list required when deck not in cache")

        print("🌐 Fetching data from Scryfall...")
        deck = Deck(deck_name)

        for entry in cards_list:
            card_data = self.fetch_card_data(entry["name"])
            if card_data:
                card_data["qty"] = entry["qty"]
                card = CardClassifier.classify(card_data)
                deck.add_card(card)

        # Save to cache
        self.save_to_cache(deck)

        return deck

    def load_deck_from_file(self, filename: str) -> Deck:
        """Load a deck from a decklist file.

        Args:
            filename: Name of the file in the input directory

        Returns:
            Deck object
        """
        filepath = os.path.join(self.input_dir, filename)

        if not os.path.exists(filepath):
            raise FileNotFoundError(f"File not found: {filepath}")

        deck_name = os.path.splitext(filename)[0]

        print(f"📄 Parsing decklist: {filename}")
        cards_list = self.parse_decklist(filepath)
        print(f"Found {len(cards_list)} unique card entries.")

        return self.load_or_fetch_deck(deck_name, cards_list)

