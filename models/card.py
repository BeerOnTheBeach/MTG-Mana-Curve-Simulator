"""Card models for different card types."""
from abc import ABC, abstractmethod
from typing import List, Dict, Any


class Card(ABC):
    """Base class for all MTG cards."""

    def __init__(
        self,
        name: str,
        mana_cost: str,
        cmc: float,
        colors: List[str],
        type_line: str,
        oracle_text: str,
        qty: int = 1,
        scryfall_uri: str = ""
    ):
        self.name = name
        self.mana_cost = mana_cost
        self.cmc = cmc
        self.colors = colors
        self.type_line = type_line
        self.oracle_text = oracle_text
        self.qty = qty
        self.scryfall_uri = scryfall_uri

    @abstractmethod
    def produces_mana(self, turn: int) -> int:
        """Return how much mana this card produces on a given turn.

        Args:
            turn: The turn number (1-indexed)

        Returns:
            Amount of mana produced
        """
        pass

    @abstractmethod
    def enters_tapped(self) -> bool:
        """Return whether this card enters the battlefield tapped."""
        pass

    def is_land(self) -> bool:
        """Check if this card is a land."""
        return "Land" in self.type_line

    def is_creature(self) -> bool:
        """Check if this card is a creature."""
        return "Creature" in self.type_line

    def is_artifact(self) -> bool:
        """Check if this card is an artifact."""
        return "Artifact" in self.type_line

    def __repr__(self):
        return f"{self.__class__.__name__}(name='{self.name}', cmc={self.cmc})"

    def to_dict(self) -> Dict[str, Any]:
        """Convert card to dictionary for JSON serialization."""
        return {
            "name": self.name,
            "mana_cost": self.mana_cost,
            "cmc": self.cmc,
            "colors": self.colors,
            "type": self.type_line,
            "oracle_text": self.oracle_text,
            "qty": self.qty,
            "card_class": self.__class__.__name__,
            "scryfall_uri": self.scryfall_uri
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Card":
        """Create a card instance from a dictionary."""
        # This will be overridden by the factory in card_classifier
        return cls(
            name=data["name"],
            mana_cost=data.get("mana_cost", ""),
            cmc=data.get("cmc", 0.0),
            colors=data.get("colors", []),
            type_line=data.get("type", ""),
            oracle_text=data.get("oracle_text", ""),
            qty=data.get("qty", 1)
        )


class Land(Card):
    """Base class for land cards."""

    def is_land(self) -> bool:
        return True


class BasicLand(Land):
    """Basic lands that produce 1 mana and enter untapped."""

    def produces_mana(self, turn: int) -> int:
        return 1

    def enters_tapped(self) -> bool:
        # Check if temporarily marked as enters tapped (e.g., from Cultivate)
        return getattr(self, '_temporary_enters_tapped', False)


class TappedLand(Land):
    """Lands that enter tapped (produce mana starting turn after played)."""

    def produces_mana(self, turn: int) -> int:
        return 1

    def enters_tapped(self) -> bool:
        return True


class ConditionalLand(Land):
    """Lands that enter tapped unless certain conditions are met.

    Examples:
    - Sunken Hollow: enters tapped unless you control Island or Swamp
    - Choked Estuary: enters tapped unless you control Island or Swamp
    - Pathway lands: always untapped but choose which color
    """

    def __init__(self, *args, required_types: List[str] = None, **kwargs):
        super().__init__(*args, **kwargs)
        # List of land types required (e.g., ["Island", "Swamp"])
        self.required_types = required_types or []
        # Store whether this land entered untapped (set by GameState.play_land)
        self._enters_untapped_this_time = False

    def produces_mana(self, turn: int) -> int:
        return 1

    def enters_tapped(self) -> bool:
        """Check if this land enters tapped.

        Uses the stored state from when it was played.
        If not yet played, defaults to True (tapped).
        """
        return not getattr(self, '_enters_untapped_this_time', False)

    def check_enters_untapped(self, battlefield_lands: List['Card']) -> bool:
        """Check if this land enters untapped based on battlefield state.

        Args:
            battlefield_lands: List of lands currently on battlefield

        Returns:
            True if enters untapped, False if enters tapped
        """
        if not self.required_types:
            return True  # No conditions, enters untapped

        # Check if we control any of the required land types
        for land in battlefield_lands:
            # Check type_line for the required types
            for required_type in self.required_types:
                if required_type.lower() in land.type_line.lower():
                    return True  # Found required type, enters untapped

        return False  # Didn't find required type, enters tapped

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["required_types"] = self.required_types
        return data


class ManaRock(Card):
    """Artifact that produces mana (e.g., Sol Ring, Arcane Signet)."""

    def __init__(self, *args, mana_amount: int = 1, **kwargs):
        super().__init__(*args, **kwargs)
        self.mana_amount = mana_amount

    def produces_mana(self, turn: int) -> int:
        return self.mana_amount

    def enters_tapped(self) -> bool:
        # Most mana rocks enter untapped, but can be extended
        return False

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["mana_amount"] = self.mana_amount
        return data


class ManaCreature(Card):
    """Creature that produces mana (e.g., mana dorks like Llanowar Elves)."""

    def __init__(self, *args, mana_amount: int = 1, has_haste: bool = False, **kwargs):
        super().__init__(*args, **kwargs)
        self.mana_amount = mana_amount
        self.has_haste = has_haste

    def produces_mana(self, turn: int) -> int:
        return self.mana_amount

    def enters_tapped(self) -> bool:
        # Creatures have summoning sickness unless they have haste
        return not self.has_haste

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["mana_amount"] = self.mana_amount
        data["has_haste"] = self.has_haste
        return data


class RampSpell(Card):
    """Spell that ramps (e.g., Cultivate, Kodama's Reach, Rampant Growth)."""

    def __init__(self, *args, lands_fetched: int = 1, lands_to_battlefield: int = 1,
                 lands_to_hand: int = 0, lands_enter_tapped: bool = True, **kwargs):
        super().__init__(*args, **kwargs)
        self.lands_fetched = lands_fetched
        self.lands_to_battlefield = lands_to_battlefield
        self.lands_to_hand = lands_to_hand
        self.lands_enter_tapped = lands_enter_tapped  # Most ramp spells put lands in tapped

    def produces_mana(self, turn: int) -> int:
        # Ramp spells don't produce mana directly
        return 0

    def enters_tapped(self) -> bool:
        return False

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["lands_fetched"] = self.lands_fetched
        data["lands_to_battlefield"] = self.lands_to_battlefield
        data["lands_to_hand"] = self.lands_to_hand
        data["lands_enter_tapped"] = self.lands_enter_tapped
        return data


class CardDrawSpell(Card):
    """Spell that draws cards."""

    def __init__(self, *args, cards_drawn: int = 1, **kwargs):
        super().__init__(*args, **kwargs)
        self.cards_drawn = cards_drawn

    def produces_mana(self, turn: int) -> int:
        return 0

    def enters_tapped(self) -> bool:
        return False

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["cards_drawn"] = self.cards_drawn
        return data


class MultiPurposeSpell(Card):
    """Spell with multiple effects (ramp + draw, or other combinations).

    Examples:
    - Kamahl's Druidic Vow: Ramp X lands + creatures/planeswalkers
    - Harmonize + Growth Spiral: Draw + ramp
    - Uro, Titan of Nature's Wrath: Draw + ramp + life
    """

    def __init__(self, *args, has_ramp: bool = False, has_draw: bool = False,
                 lands_to_battlefield: int = 0, cards_drawn: int = 0, **kwargs):
        super().__init__(*args, **kwargs)
        self.has_ramp = has_ramp
        self.has_draw = has_draw
        self.lands_to_battlefield = lands_to_battlefield
        self.cards_drawn = cards_drawn

    def produces_mana(self, turn: int) -> int:
        return 0

    def enters_tapped(self) -> bool:
        return False

    def to_dict(self) -> Dict[str, Any]:
        data = super().to_dict()
        data["has_ramp"] = self.has_ramp
        data["has_draw"] = self.has_draw
        data["lands_to_battlefield"] = self.lands_to_battlefield
        data["cards_drawn"] = self.cards_drawn
        return data


class GenericCard(Card):
    """Generic card that doesn't produce mana or have special effects."""

    def produces_mana(self, turn: int) -> int:
        return 0

    def enters_tapped(self) -> bool:
        return False

