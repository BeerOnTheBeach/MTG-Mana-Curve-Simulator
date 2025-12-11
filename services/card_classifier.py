"""Card classification logic to determine card types and abilities."""
import re
from typing import Dict, Any, List
from models.card import (
    Card, BasicLand, TappedLand, ManaRock, ManaCreature,
    RampSpell, CardDrawSpell, MultiPurposeSpell, GenericCard
)


class CardClassifier:
    """Classifies cards based on their properties and oracle text."""

    # Basic land names
    BASIC_LANDS = {"Plains", "Island", "Swamp", "Mountain", "Forest", "Wastes"}

    # Keywords that indicate tapped lands
    TAPPED_KEYWORDS = [
        "enters the battlefield tapped",
        "enters tapped",
        "comes into play tapped"
    ]

    # Mana production patterns
    MANA_PRODUCTION_PATTERNS = [
        r"{T}:\s*Add\s+{([WUBRGC])}{([WUBRGC])}",  # Two mana
        r"{T}:\s*Add\s+{([WUBRGC])}",  # One mana
        r"{T}:\s*Add\s+one\s+mana",
        r"add.*mana",
    ]

    # Ramp spell indicators
    RAMP_KEYWORDS = [
        "search your library for.*land",
        "put.*land.*onto the battlefield",
        "search for a land",
        "search your library for up to.*basic land",
    ]

    # Card draw indicators
    CARD_DRAW_KEYWORDS = [
        r"draw\s+(\d+)\s+card",
        r"draw\s+a\s+card",
        r"each player draws",
    ]

    @classmethod
    def classify(cls, card_data: Dict[str, Any]) -> Card:
        """Classify a card and return the appropriate Card subclass instance.

        Args:
            card_data: Dictionary containing card information from Scryfall

        Returns:
            Appropriate Card subclass instance
        """
        name = card_data["name"]
        mana_cost = card_data.get("mana_cost", "")
        cmc = card_data.get("cmc", 0.0)
        colors = card_data.get("colors", [])
        type_line = card_data.get("type", "")
        oracle_text_raw = card_data.get("oracle_text", "") or ""
        oracle_text = oracle_text_raw.lower()
        qty = card_data.get("qty", 1)
        scryfall_uri = card_data.get("scryfall_uri", "")

        # Check if it's a land
        if "Land" in type_line:
            return cls._classify_land(name, oracle_text, card_data)

        # Check if it's a mana-producing artifact (mana rock)
        if "Artifact" in type_line and cls._produces_mana(oracle_text):
            mana_amount = cls._extract_mana_amount(oracle_text)
            return ManaRock(
                name=name,
                mana_cost=mana_cost,
                cmc=cmc,
                colors=colors,
                type_line=type_line,
                oracle_text=oracle_text_raw,
                qty=qty,
                mana_amount=mana_amount,
                scryfall_uri=scryfall_uri
            )

        # Check if it's a mana-producing creature
        if "Creature" in type_line and cls._produces_mana(oracle_text):
            mana_amount = cls._extract_mana_amount(oracle_text)
            has_haste = "haste" in oracle_text
            return ManaCreature(
                name=name,
                mana_cost=mana_cost,
                cmc=cmc,
                colors=colors,
                type_line=type_line,
                oracle_text=oracle_text_raw,
                qty=qty,
                mana_amount=mana_amount,
                has_haste=has_haste,
                scryfall_uri=scryfall_uri
            )

        # Check if it has BOTH ramp and draw (multi-purpose)
        is_ramp = cls._is_ramp_spell(oracle_text, type_line)
        is_draw = cls._is_card_draw(oracle_text)

        if is_ramp and is_draw:
            lands_to_battlefield, lands_to_hand, lands_enter_tapped = cls._extract_ramp_details(oracle_text)
            cards_drawn = cls._extract_cards_drawn(oracle_text)
            return MultiPurposeSpell(
                name=name,
                mana_cost=mana_cost,
                cmc=cmc,
                colors=colors,
                type_line=type_line,
                oracle_text=oracle_text_raw,
                qty=qty,
                has_ramp=True,
                has_draw=True,
                lands_to_battlefield=lands_to_battlefield,
                cards_drawn=cards_drawn,
                scryfall_uri=scryfall_uri
            )

        # Check if it's a ramp spell (only ramp)
        if is_ramp:
            lands_to_battlefield, lands_to_hand, lands_enter_tapped = cls._extract_ramp_details(oracle_text)
            return RampSpell(
                name=name,
                mana_cost=mana_cost,
                cmc=cmc,
                colors=colors,
                type_line=type_line,
                oracle_text=oracle_text_raw,
                qty=qty,
                lands_to_battlefield=lands_to_battlefield,
                lands_to_hand=lands_to_hand,
                lands_enter_tapped=lands_enter_tapped,
                scryfall_uri=scryfall_uri
            )

        # Check if it draws cards (only draw)
        if is_draw:
            cards_drawn = cls._extract_cards_drawn(oracle_text)
            return CardDrawSpell(
                name=name,
                mana_cost=mana_cost,
                cmc=cmc,
                colors=colors,
                type_line=type_line,
                oracle_text=oracle_text_raw,
                qty=qty,
                cards_drawn=cards_drawn,
                scryfall_uri=scryfall_uri
            )

        # Default: generic card
        return GenericCard(
            name=name,
            mana_cost=mana_cost,
            cmc=cmc,
            colors=colors,
            type_line=type_line,
            oracle_text=oracle_text_raw,
            qty=qty,
            scryfall_uri=scryfall_uri
        )

    @classmethod
    def _classify_land(cls, name: str, oracle_text: str, card_data: Dict[str, Any]) -> Card:
        """Classify a land card."""
        oracle_text_raw = card_data.get("oracle_text", "") or ""
        scryfall_uri = card_data.get("scryfall_uri", "")

        # Check if it's a basic land
        if name in cls.BASIC_LANDS:
            return BasicLand(
                name=card_data["name"],
                mana_cost=card_data.get("mana_cost", ""),
                cmc=card_data.get("cmc", 0.0),
                colors=card_data.get("colors", []),
                type_line=card_data.get("type", ""),
                oracle_text=oracle_text_raw,
                qty=card_data.get("qty", 1),
                scryfall_uri=scryfall_uri
            )

        # Check for conditional lands (e.g., "enters tapped unless you control...")
        if "enters" in oracle_text and "tapped unless" in oracle_text:
            # Extract required land types
            required_types = cls._extract_required_land_types(oracle_text)
            from models.card import ConditionalLand
            return ConditionalLand(
                name=card_data["name"],
                mana_cost=card_data.get("mana_cost", ""),
                cmc=card_data.get("cmc", 0.0),
                colors=card_data.get("colors", []),
                type_line=card_data.get("type", ""),
                oracle_text=oracle_text_raw,
                qty=card_data.get("qty", 1),
                required_types=required_types,
                scryfall_uri=scryfall_uri
            )

        # Check if it enters tapped (always)
        is_tapped = any(keyword in oracle_text for keyword in cls.TAPPED_KEYWORDS)

        if is_tapped:
            return TappedLand(
                name=card_data["name"],
                mana_cost=card_data.get("mana_cost", ""),
                cmc=card_data.get("cmc", 0.0),
                colors=card_data.get("colors", []),
                type_line=card_data.get("type", ""),
                oracle_text=oracle_text_raw,
                qty=card_data.get("qty", 1),
                scryfall_uri=scryfall_uri
            )
        else:
            # Untapped non-basic land (e.g., Command Tower)
            return BasicLand(
                name=card_data["name"],
                mana_cost=card_data.get("mana_cost", ""),
                cmc=card_data.get("cmc", 0.0),
                colors=card_data.get("colors", []),
                type_line=card_data.get("type", ""),
                oracle_text=oracle_text_raw,
                qty=card_data.get("qty", 1),
                scryfall_uri=scryfall_uri
            )

    @classmethod
    def _extract_required_land_types(cls, oracle_text: str) -> List[str]:
        """Extract required land types from conditional land text.

        Examples:
        - "unless you control an Island or a Swamp" → ["Island", "Swamp"]
        - "unless you control two or more lands" → []
        """
        import re
        required_types = []

        # Pattern: "unless you control [a/an] [TYPE] or [a/an] [TYPE]"
        land_types = ["Plains", "Island", "Swamp", "Mountain", "Forest"]

        for land_type in land_types:
            # Case insensitive search for land type names
            if re.search(rf'\b{land_type}\b', oracle_text, re.IGNORECASE):
                required_types.append(land_type)

        return required_types

    @classmethod
    def _produces_mana(cls, oracle_text: str) -> bool:
        """Check if oracle text indicates mana production."""
        return any(re.search(pattern, oracle_text, re.IGNORECASE)
                   for pattern in cls.MANA_PRODUCTION_PATTERNS)

    @classmethod
    def _extract_mana_amount(cls, oracle_text: str) -> int:
        """Extract how much mana a card produces."""
        # Check for patterns like "Add {C}{C}" (two mana)
        two_mana_match = re.search(r"{T}:\s*Add\s+{[WUBRGC]}{[WUBRGC]}", oracle_text, re.IGNORECASE)
        if two_mana_match:
            return 2

        # Default to 1 mana
        return 1

    @classmethod
    def _is_ramp_spell(cls, oracle_text: str, type_line: str) -> bool:
        """Check if card is a ramp spell."""
        if "Land" in type_line or "Creature" in type_line or "Artifact" in type_line:
            return False

        return any(re.search(keyword, oracle_text, re.IGNORECASE)
                   for keyword in cls.RAMP_KEYWORDS)

    @classmethod
    def _extract_ramp_details(cls, oracle_text: str) -> tuple[int, int, bool]:
        """Extract how many lands go to battlefield vs hand, and if they enter tapped.

        Returns:
            (lands_to_battlefield, lands_to_hand, lands_enter_tapped)
        """
        lands_to_battlefield = 0
        lands_to_hand = 0
        lands_enter_tapped = True  # Default: most ramp puts lands in tapped

        # Check for untapped keywords
        if "untapped" in oracle_text or "onto the battlefield. it" in oracle_text:
            lands_enter_tapped = False

        # Common patterns
        if "put" in oracle_text and "onto the battlefield" in oracle_text:
            # Check if explicitly tapped
            if "onto the battlefield tapped" in oracle_text:
                lands_enter_tapped = True
            elif "untapped" not in oracle_text and "onto the battlefield. it" not in oracle_text:
                # If it says "onto the battlefield" without tapped/untapped, assume untapped
                # (Unless Cultivate-style which we check below)
                lands_enter_tapped = False

            # Try to extract number
            match = re.search(r"up to (\w+) .*land.*onto the battlefield", oracle_text)
            if match:
                num_word = match.group(1)
                lands_to_battlefield = cls._word_to_number(num_word)
            else:
                lands_to_battlefield = 1

        if "into your hand" in oracle_text or "to your hand" in oracle_text:
            match = re.search(r"up to (\w+) .*land.*hand", oracle_text)
            if match:
                num_word = match.group(1)
                lands_to_hand = cls._word_to_number(num_word)
            else:
                lands_to_hand = 1

        # Cultivate/Kodama's Reach pattern (one to battlefield TAPPED, one to hand)
        if "search your library for up to two basic land" in oracle_text:
            if "put one onto the battlefield tapped" in oracle_text:
                lands_to_battlefield = 1
                lands_to_hand = 1
                lands_enter_tapped = True

        return lands_to_battlefield, lands_to_hand, lands_enter_tapped

    @classmethod
    def _is_card_draw(cls, oracle_text: str) -> bool:
        """Check if card draws cards."""
        return any(re.search(pattern, oracle_text, re.IGNORECASE)
                   for pattern in cls.CARD_DRAW_KEYWORDS)

    @classmethod
    def _extract_cards_drawn(cls, oracle_text: str) -> int:
        """Extract number of cards drawn."""
        match = re.search(r"draw\s+(\d+)\s+card", oracle_text, re.IGNORECASE)
        if match:
            return int(match.group(1))
        return 1

    @staticmethod
    def _word_to_number(word: str) -> int:
        """Convert number words to integers."""
        word_map = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10
        }
        return word_map.get(word.lower(), 1)

