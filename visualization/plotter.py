"""Plotting and visualization for mana curves."""
from typing import Dict, List
from statistics import mean, median, pstdev
import matplotlib.pyplot as plt


class ManaPlotter:
    """Creates visualizations of mana availability over turns."""

    @staticmethod
    def plot_mana_curve(results: Dict[int, List[int]], deck_name: str, output_file: str = None):
        """Create a mana curve plot with average, median, and dispersion.

        Args:
            results: Dictionary mapping turn number to list of mana values
            deck_name: Name of the deck (for title)
            output_file: Optional output filename (defaults to {deck_name}_mana-curve.png)
        """
        if output_file is None:
            output_file = f"{deck_name}_mana-curve.png"

        turns = sorted(results.keys())

        avgs = []
        meds = []
        stds = []

        print("\n=== Mana Availability per Turn ===")
        for t in turns:
            vals = results[t]
            avg = mean(vals)
            med = median(vals)
            std = pstdev(vals)

            avgs.append(avg)
            meds.append(med)
            stds.append(std)

            print(
                f"Turn {t}: "
                f"avg={round(avg, 3)}, "
                f"median={round(med, 3)}, "
                f"std-dev={round(std, 3)}"
            )

        # Create plot
        plt.figure(figsize=(10, 5))

        avg_line = [round(x, 3) for x in avgs]
        med_line = [round(x, 3) for x in meds]
        upper = [a + s for a, s in zip(avgs, stds)]
        lower = [a - s for a, s in zip(avgs, stds)]

        # Shaded area for dispersion
        plt.fill_between(turns, lower, upper, color="lightblue", alpha=0.3,
                         label="Dispersion (avg ± std-dev)")

        # Lines for average and median
        plt.plot(turns, avg_line, marker="o", linewidth=2, color="blue", label="Average")
        plt.plot(turns, med_line, marker="o", linewidth=2, color="green", label="Median")

        plt.title(f"Mana Availability per Turn - {deck_name}")
        plt.xlabel("Turn Number")
        plt.ylabel("Available Mana (Lands in Play)")
        plt.grid(True, linestyle="--", alpha=0.4)
        plt.legend()

        # Force x-axis to show each turn number
        plt.xticks(turns)
        # Force y-axis to show each integer mana value
        max_mana = max(upper) + 1
        plt.yticks(range(0, int(max_mana) + 1))

        # Save
        plt.savefig(output_file)
        print(f"\n📊 Mana curve graph saved: {output_file}")
        plt.close()

    @staticmethod
    def print_deck_stats(deck):
        """Print statistics about the deck composition.

        Args:
            deck: Deck object to analyze
        """
        print(f"\n=== Deck Statistics: {deck.name} ===")
        print(f"Total cards: {len(deck)}")
        print(f"Unique cards: {len(deck.cards)}")

        lands = deck.get_lands()
        print(f"Lands: {sum(card.qty for card in lands)}")

        mana_sources = deck.get_mana_sources()
        print(f"Total mana sources: {sum(card.qty for card in mana_sources)}")

        # Count card types
        from models.card import (BasicLand, TappedLand, ManaRock,
                                 ManaCreature, RampSpell, CardDrawSpell)

        type_counts = {
            "Basic/Untapped Lands": 0,
            "Tapped Lands": 0,
            "Mana Rocks": 0,
            "Mana Creatures": 0,
            "Ramp Spells": 0,
            "Card Draw": 0,
            "Other": 0
        }

        for card in deck.cards:
            if isinstance(card, BasicLand):
                type_counts["Basic/Untapped Lands"] += card.qty
            elif isinstance(card, TappedLand):
                type_counts["Tapped Lands"] += card.qty
            elif isinstance(card, ManaRock):
                type_counts["Mana Rocks"] += card.qty
            elif isinstance(card, ManaCreature):
                type_counts["Mana Creatures"] += card.qty
            elif isinstance(card, RampSpell):
                type_counts["Ramp Spells"] += card.qty
            elif isinstance(card, CardDrawSpell):
                type_counts["Card Draw"] += card.qty
            else:
                type_counts["Other"] += card.qty

        print("\nCard Type Breakdown:")
        for card_type, count in type_counts.items():
            if count > 0:
                print(f"  {card_type}: {count}")

