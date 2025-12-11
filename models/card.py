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
        qty: int = 1
    ):
        self.name = name
        self.mana_cost = mana_cost
        self.cmc = cmc
        self.colors = colors
        self.type_line = type_line
        self.oracle_text = oracle_text
        self.qty = qty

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
            "card_class": self.__class__.__name__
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
        return False


class TappedLand(Land):
    """Lands that enter tapped (produce mana starting turn after played)."""

    def produces_mana(self, turn: int) -> int:
        return 1

    def enters_tapped(self) -> bool:
        return True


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
                 lands_to_hand: int = 0, **kwargs):
        super().__init__(*args, **kwargs)
        self.lands_fetched = lands_fetched
        self.lands_to_battlefield = lands_to_battlefield
        self.lands_to_hand = lands_to_hand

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


class GenericCard(Card):
    """Generic card that doesn't produce mana or have special effects."""

    def produces_mana(self, turn: int) -> int:
        return 0

    def enters_tapped(self) -> bool:
        return False

