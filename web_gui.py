#!/usr/bin/env python3
"""Launch web GUI for MTG Mana Curve Simulator - Fixed for Gradio 6.0"""
import gradio as gr
import os
import matplotlib.pyplot as plt
from statistics import mean, median, pstdev, quantiles
from typing import Optional

from models import Deck
from services import DeckLoader
from simulation import ManaSimulator
from models.card import (BasicLand, TappedLand, ConditionalLand, ManaRock,
                         ManaCreature, RampSpell, CardDrawSpell, MultiPurposeSpell)


class WebGUI:
    """Web-based GUI using Gradio."""

    def __init__(self, output_dir: str = "outputs"):
        self.deck_loader = DeckLoader(input_dir="inputs", output_dir="decks")
        self.current_deck: Optional[Deck] = None
        self.simulation_results: Optional[dict] = None
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def get_cached_decks(self):
        """Get list of cached deck names."""
        if os.path.exists("decks"):
            return sorted([f[:-5] for f in os.listdir("decks") if f.endswith(".json")])
        return []

    def delete_deck(self, deck_name: str):
        """Delete a cached deck."""
        base_style = "background: #27272a; border: 1px solid #424242; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #f4f4f5;"

        if not deck_name:
            return f"<pre style='{base_style}'>❌ Please select a deck to delete.</pre>", "**📦 Currently Loaded:** None", gr.Dropdown(choices=self.get_cached_decks())

        try:
            deck_path = os.path.join("decks", f"{deck_name}.json")
            if not os.path.exists(deck_path):
                return f"<pre style='{base_style}'>❌ Deck '{deck_name}' not found.</pre>", "**📦 Currently Loaded:** None", gr.Dropdown(choices=self.get_cached_decks())

            os.remove(deck_path)

            # Clear current deck if it was the one deleted
            header = "**📦 Currently Loaded:** None"
            if self.current_deck and self.current_deck.name == deck_name:
                self.current_deck = None
            else:
                header = f"**📦 Currently Loaded:** {self.current_deck.name}" if self.current_deck else "**📦 Currently Loaded:** None"

            return f"<pre style='{base_style}'>✅ Successfully deleted deck: {deck_name}</pre>", header, gr.Dropdown(choices=self.get_cached_decks())
        except Exception as e:
            return f"<pre style='{base_style}'>❌ Error deleting deck: {e}</pre>", "**📦 Currently Loaded:** None", gr.Dropdown(choices=self.get_cached_decks())

    def load_cached_deck(self, deck_name: str):
        """Load a cached deck."""
        base_style = "background: #27272a; border: 1px solid #424242; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #f4f4f5;"

        if not deck_name:
            return f"<pre style='{base_style}'>❌ Please select a deck.</pre>"

        try:
            self.current_deck = self.deck_loader.load_from_cache(deck_name)
            if self.current_deck is None:
                return f"<pre style='{base_style}'>❌ Deck '{deck_name}' not found in cache.</pre>"

            info = self.get_deck_info()
            return info
        except Exception as e:
            return f"<pre style='{base_style}'>❌ Error loading deck: {e}</pre>"

    def load_cached_deck_wrapper(self, deck_name: str):
        """Wrapper to update both deck info and header."""
        info = self.load_cached_deck(deck_name)
        header = f"**📦 Currently Loaded:** {deck_name}" if self.current_deck else "**📦 Currently Loaded:** None"
        return info, header

    def load_pasted_deck(self, deck_name: str, decklist_text: str):
        """Load deck from pasted text with progress feedback."""
        base_style = "background: #27272a; border: 1px solid #424242; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #f4f4f5;"

        if not deck_name or not deck_name.strip():
            return f"<pre style='{base_style}'>❌ Please enter a deck name.</pre>"

        if not decklist_text or not decklist_text.strip():
            return f"<pre style='{base_style}'>❌ Please paste a valid decklist.</pre>"

        try:
            # Clean deck name (remove any special characters)
            deck_name = deck_name.strip().replace(" ", "_")

            # Check if already cached
            cached_deck = self.deck_loader.load_from_cache(deck_name)
            if cached_deck is not None:
                self.current_deck = cached_deck
                info = self.get_deck_info()
                return info

            # Not cached - need to fetch from Scryfall
            # Parse the decklist directly from string
            cards_list = self.deck_loader.parse_decklist_string(decklist_text)
            card_count = len(cards_list)

            initial_message = f"<pre style='{base_style}'>"
            initial_message += f"⏳ <strong>Loading deck: {deck_name}</strong>\n\n"
            initial_message += f"📝 Found {card_count} unique cards\n\n"
            initial_message += f"🌐 Fetching data from Scryfall API...\n\n"
            initial_message += f"⚠️ This may take 30-60 seconds for uncached decks\n\n"
            initial_message += "Please wait..."
            initial_message += "</pre>"

            # This will take time - show initial feedback
            yield initial_message

            # Capture stdout to show "Found: xxx" messages
            import sys
            from io import StringIO
            old_stdout = sys.stdout
            sys.stdout = captured_output = StringIO()

            try:
                # Load and fetch from Scryfall directly from parsed cards
                self.current_deck = self.deck_loader.load_or_fetch_deck(deck_name, cards_list)

                # Get captured output
                output = captured_output.getvalue()
            finally:
                sys.stdout = old_stdout


            # Show success with captured output
            info = self.get_deck_info()

            # Prepend success message to the HTML
            success_html = info.replace("<pre style=",
                f"<pre style='{base_style}'>✅ <strong>Successfully loaded and cached: {deck_name}</strong>\n\n" +
                ("=" * 60 + "\nFetching Progress:\n\n" + output + "=" * 60 + "\n\n" if output else "") +
                "<pre style=")

            # If no output, just prepend success
            if not output:
                success_html = info.replace(f"<pre style='{base_style}'>",
                    f"<pre style='{base_style}'>✅ <strong>Successfully loaded and cached: {deck_name}</strong>\n\n")

            yield success_html

        except Exception as e:
            import traceback
            error_msg = f"<pre style='{base_style}'>❌ <strong>Error loading deck:</strong> {e}\n\n"
            error_msg += traceback.format_exc()
            error_msg += "</pre>"
            yield error_msg

    def load_pasted_deck_wrapper(self, deck_name: str, decklist_text: str):
        """Wrapper to update both deck info and header."""
        try:
            for info in self.load_pasted_deck(deck_name, decklist_text):
                header = f"**📦 Currently Loaded:** {deck_name}" if self.current_deck else "**📦 Currently Loaded:** None"
                yield info, header
        except Exception as e:
            import traceback
            base_style = "background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #374151;"
            error_msg = f"<pre style='{base_style}'>❌ <strong>Unexpected Error:</strong> {e}\n\n{traceback.format_exc()}</pre>"
            yield error_msg, "**📦 Currently Loaded:** None"

    def get_deck_info(self) -> str:
        """Get formatted deck information as HTML with clickable links."""
        base_style = "background: #27272a; border: 1px solid #424242; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #f4f4f5;"

        if not self.current_deck:
            return f"<pre style='{base_style}'>No deck loaded.</pre>"

        html = f"<pre style='{base_style}'>"
        html += f"<strong>=== Deck: {self.current_deck.name} ===</strong>\n\n"
        html += f"Total cards: {len(self.current_deck)}\n"
        html += f"Unique cards: {len(self.current_deck.cards)}\n\n"

        lands = self.current_deck.get_lands()
        html += f"Lands: {sum(card.qty for card in lands)}\n"

        mana_sources = self.current_deck.get_mana_sources()
        html += f"Total mana sources: {sum(card.qty for card in mana_sources)}\n\n"

        html += "<strong>=== Card Type Breakdown ===</strong>\n\n"

        # Group cards by type
        type_groups = {
            "Basic/Untapped Lands": [],
            "Conditional Lands": [],
            "Tapped Lands": [],
            "Mana Rocks": [],
            "Mana Creatures": [],
            "Ramp Spells": [],
            "Card Draw": [],
            "Multi-Purpose (Ramp+Draw/etc)": [],
            "Other": []
        }

        for card in self.current_deck.cards:
            if isinstance(card, BasicLand):
                type_groups["Basic/Untapped Lands"].append(card)
            elif isinstance(card, ConditionalLand):
                type_groups["Conditional Lands"].append(card)
            elif isinstance(card, TappedLand):
                type_groups["Tapped Lands"].append(card)
            elif isinstance(card, ManaRock):
                type_groups["Mana Rocks"].append(card)
            elif isinstance(card, ManaCreature):
                type_groups["Mana Creatures"].append(card)
            elif isinstance(card, MultiPurposeSpell):
                type_groups["Multi-Purpose (Ramp+Draw/etc)"].append(card)
            elif isinstance(card, RampSpell):
                type_groups["Ramp Spells"].append(card)
            elif isinstance(card, CardDrawSpell):
                type_groups["Card Draw"].append(card)
            else:
                type_groups["Other"].append(card)

        # Display each category with card list
        for category, cards in type_groups.items():
            if cards:
                total = sum(card.qty for card in cards)
                html += f"<strong>{category}: {total}</strong>\n"
                for card in sorted(cards, key=lambda c: c.name):
                    # Create clickable link
                    if hasattr(card, 'scryfall_uri') and card.scryfall_uri:
                        html += f"  {card.qty}x <a href='{card.scryfall_uri}' target='_blank' style='color: #2563eb; text-decoration: none;'>{card.name}</a>\n"
                    else:
                        # Fallback: Create Scryfall search URL
                        search_name = card.name.replace(" ", "+").replace(",", "%2C").replace("//", "%2F%2F")
                        search_url = f"https://scryfall.com/search?q=!%22{search_name}%22"
                        html += f"  {card.qty}x <a href='{search_url}' target='_blank' style='color: #2563eb; text-decoration: none;'>{card.name}</a>\n"

                html += "\n"

        html += "</pre>"
        return html


    def filter_deck_by_card_types(self, include_basic_lands, include_tapped_lands,
                                   include_mana_rocks, include_mana_creatures,
                                   include_ramp_spells, include_card_draw):
        """Create a filtered deck based on selected card types."""
        if not self.current_deck:
            return None

        filtered_deck = Deck(name=self.current_deck.name, output_dir=self.output_dir)

        for card in self.current_deck.cards:
            include = False

            if isinstance(card, BasicLand) and include_basic_lands:
                include = True
            elif isinstance(card, ConditionalLand) and include_basic_lands:
                include = True  # Conditional lands treated as basic lands for filtering
            elif isinstance(card, TappedLand) and include_tapped_lands:
                include = True
            elif isinstance(card, ManaRock) and include_mana_rocks:
                include = True
            elif isinstance(card, ManaCreature) and include_mana_creatures:
                include = True
            elif isinstance(card, RampSpell) and include_ramp_spells:
                include = True
            elif isinstance(card, CardDrawSpell) and include_card_draw:
                include = True
            elif not isinstance(card, (BasicLand, ConditionalLand, TappedLand, ManaRock, ManaCreature, RampSpell, CardDrawSpell)):
                include = True  # Always include other cards

            if include:
                filtered_deck.add_card(card)

        return filtered_deck

    def run_simulation_with_progress(self, num_sims, max_turns, show_quantiles,
                                     show_percentiles, show_distribution,
                                     include_basic_lands, include_tapped_lands,
                                     include_mana_rocks, include_mana_creatures,
                                     include_ramp_spells, include_card_draw,
                                     graph_type, progress=gr.Progress()):
        """Run simulation with progress tracking and card type filtering."""
        if not self.current_deck:
            return "❌ Please load a deck first.", None, None, None

        try:
            # Filter deck based on card type selections
            filtered_deck = self.filter_deck_by_card_types(
                include_basic_lands, include_tapped_lands, include_mana_rocks,
                include_mana_creatures, include_ramp_spells, include_card_draw
            )

            if not filtered_deck or len(filtered_deck) == 0:
                return "❌ No cards selected! Enable at least some card types.", None, None, None

            results = {turn: [] for turn in range(1, max_turns + 1)}
            progress(0, desc="Starting simulation...")

            for i in range(num_sims):
                simulator = ManaSimulator(filtered_deck)
                game_result = simulator.simulate_game(max_turns)
                for turn, mana in game_result.items():
                    results[turn].append(mana)

                if (i + 1) % 100 == 0:
                    progress((i + 1) / num_sims, desc=f"Simulating game {i + 1}/{num_sims}")

            self.simulation_results = results

            # Create graphs based on selected type
            if graph_type == "Side-by-side Comparison":
                fig = self.create_comparison_graphs(results, show_quantiles, show_percentiles, show_distribution)
            elif graph_type == "Histogram":
                fig = self.create_histogram_graph(results)
            elif graph_type == "Cumulative Distribution":
                fig = self.create_cumulative_graph(results)
            else:  # Standard
                fig = self.create_graph(results, show_quantiles, show_percentiles, show_distribution)

            stats = self.generate_statistics(results)
            filter_info = self.get_filter_info(include_basic_lands, include_tapped_lands,
                                              include_mana_rocks, include_mana_creatures,
                                              include_ramp_spells, include_card_draw, filtered_deck)

            output_file = os.path.join(self.output_dir, f"{self.current_deck.name}_mana-curve.png")
            fig.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close(fig)  # Close the figure to free memory

            status_msg = f"✅ Simulation complete! Ran {num_sims:,} games.\n💾 Saved to: {output_file}\n\n{filter_info}"
            return status_msg, stats, filter_info, output_file

        except Exception as e:
            import traceback
            return f"❌ Simulation error: {e}\n{traceback.format_exc()}", None, None, None

    def get_filter_info(self, include_basic_lands, include_tapped_lands,
                       include_mana_rocks, include_mana_creatures,
                       include_ramp_spells, include_card_draw, filtered_deck):
        """Get information about what was filtered."""
        enabled = []
        if include_basic_lands: enabled.append("Basic Lands")
        if include_tapped_lands: enabled.append("Tapped Lands")
        if include_mana_rocks: enabled.append("Mana Rocks")
        if include_mana_creatures: enabled.append("Mana Creatures")
        if include_ramp_spells: enabled.append("Ramp Spells")
        if include_card_draw: enabled.append("Card Draw")

        info = f"📊 Filtered Deck: {len(filtered_deck)} cards\n"
        info += f"Included types: {', '.join(enabled) if enabled else 'None'}\n"
        info += f"Original deck: {len(self.current_deck)} cards"
        return info

    def create_comparison_graphs(self, results, show_quantiles, show_percentiles, show_distribution):
        """Create side-by-side comparison of different graph types."""
        fig, axes = plt.subplots(1, 3, figsize=(24, 7))

        # Graph 1: Standard line plot
        self._plot_standard(axes[0], results, show_quantiles, show_percentiles, show_distribution)
        axes[0].set_title("Standard Mana Curve", fontsize=12, fontweight='bold')

        # Graph 2: Histogram for turn 5
        self._plot_histogram_single(axes[1], results, turn=5)
        axes[1].set_title("Turn 5 Mana Distribution", fontsize=12, fontweight='bold')

        # Graph 3: Cumulative probability
        self._plot_cumulative_single(axes[2], results)
        axes[2].set_title("Cumulative Probability", fontsize=12, fontweight='bold')

        plt.tight_layout()
        return fig

    def create_histogram_graph(self, results):
        """Create histogram showing mana distribution for multiple turns."""
        fig, axes = plt.subplots(2, 3, figsize=(20, 12))
        axes = axes.flatten()

        key_turns = [3, 4, 5, 6, 7, 8]
        for idx, turn in enumerate(key_turns):
            if turn in results:
                self._plot_histogram_single(axes[idx], results, turn)
                axes[idx].set_title(f"Turn {turn}", fontsize=11, fontweight='bold')

        plt.suptitle(f"Mana Distribution by Turn - {self.current_deck.name}", fontsize=14, fontweight='bold')
        plt.tight_layout()
        return fig

    def create_cumulative_graph(self, results):
        """Create cumulative distribution graph."""
        fig, ax = plt.subplots(figsize=(16, 9))
        self._plot_cumulative_single(ax, results, detailed=True)
        ax.set_title(f"Cumulative Mana Distribution - {self.current_deck.name}", fontsize=14, fontweight='bold')
        plt.tight_layout()
        return fig

    def _plot_histogram_single(self, ax, results, turn):
        """Plot histogram for a single turn."""
        if turn not in results:
            return

        vals = results[turn]
        ax.hist(vals, bins=range(0, max(vals)+2), alpha=0.7, color='steelblue', edgecolor='black')
        ax.axvline(mean(vals), color='red', linestyle='--', linewidth=2, label=f'Mean: {mean(vals):.2f}')
        ax.axvline(median(vals), color='green', linestyle='--', linewidth=2, label=f'Median: {median(vals):.0f}')
        ax.set_xlabel("Mana Available", fontsize=10)
        ax.set_ylabel("Frequency", fontsize=10)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)

    def _plot_cumulative_single(self, ax, results, detailed=False):
        """Plot cumulative distribution."""
        turns = sorted(results.keys())

        if detailed:
            # Show multiple percentile lines
            for percentile in [10, 25, 50, 75, 90]:
                values = []
                for turn in turns:
                    vals = sorted(results[turn])
                    idx = int(len(vals) * percentile / 100)
                    values.append(vals[idx])
                ax.plot(turns, values, marker='o', label=f'{percentile}th percentile', linewidth=2)
        else:
            # Show key percentiles only
            for percentile, color in [(25, 'orange'), (50, 'green'), (75, 'purple')]:
                values = []
                for turn in turns:
                    vals = sorted(results[turn])
                    idx = int(len(vals) * percentile / 100)
                    values.append(vals[idx])
                ax.plot(turns, values, marker='o', label=f'{percentile}th %ile',
                       linewidth=2, color=color)

        ax.set_xlabel("Turn Number", fontsize=10)
        ax.set_ylabel("Mana Available", fontsize=10)
        ax.legend(fontsize=9)
        ax.grid(True, alpha=0.3)
        ax.set_xticks(turns)

    def _plot_standard(self, ax, results, show_quantiles, show_percentiles, show_distribution):
        """Plot standard mana curve on given axes."""
        turns = sorted(results.keys())
        avgs, meds, stds, q25s, q75s, p10s, p90s = [], [], [], [], [], [], []

        for turn in turns:
            vals = results[turn]
            avgs.append(mean(vals))
            meds.append(median(vals))
            stds.append(pstdev(vals))

            if show_quantiles:
                qs = quantiles(vals, n=4)
                q25s.append(qs[0])
                q75s.append(qs[2])

            if show_percentiles:
                sorted_vals = sorted(vals)
                p10s.append(sorted_vals[len(sorted_vals) // 10])
                p90s.append(sorted_vals[9 * len(sorted_vals) // 10])

        if show_distribution:
            upper = [a + s for a, s in zip(avgs, stds)]
            lower = [a - s for a, s in zip(avgs, stds)]
            ax.fill_between(turns, lower, upper, color="lightblue", alpha=0.3, label="±1 Std Dev")

        if show_percentiles:
            ax.fill_between(turns, p10s, p90s, color="lightgreen", alpha=0.2, label="10th-90th %ile")

        if show_quantiles:
            ax.plot(turns, q25s, '--', color="purple", alpha=0.5, label="25th %ile")
            ax.plot(turns, q75s, '--', color="purple", alpha=0.5, label="75th %ile")

        ax.plot(turns, avgs, marker="o", linewidth=2, color="blue", label="Average")
        ax.plot(turns, meds, marker="s", linewidth=2, color="green", label="Median")

        ax.set_xlabel("Turn Number", fontsize=10)
        ax.set_ylabel("Available Mana", fontsize=10)
        ax.grid(True, linestyle="--", alpha=0.4)
        ax.legend(loc='upper left', fontsize=8)
        ax.set_xticks(turns)

    def create_graph(self, results, show_quantiles, show_percentiles, show_distribution):
        """Create standard mana curve graph."""
        fig, ax = plt.subplots(figsize=(14, 8))
        self._plot_standard(ax, results, show_quantiles, show_percentiles, show_distribution)
        ax.set_title(f"Mana Availability - {self.current_deck.name}", fontsize=14, fontweight='bold')
        plt.tight_layout()
        return fig


    def generate_statistics(self, results):
        """Generate detailed statistics text."""
        stats = f"=== Simulation Statistics ===\n\nDeck: {self.current_deck.name}\nSimulations: {len(list(results.values())[0]):,}\n\n"
        stats += "Turn | Avg  | Med  | StdDev | Min | Max | 25% | 75%\n" + "-" * 60 + "\n"

        for turn in sorted(results.keys()):
            vals = results[turn]
            avg, med, std = mean(vals), median(vals), pstdev(vals)
            min_val, max_val = min(vals), max(vals)
            qs = quantiles(vals, n=4)
            stats += f"{turn:4d} | {avg:4.2f} | {med:4.1f} | {std:6.3f} | {min_val:3d} | {max_val:3d} | {qs[0]:4.1f} | {qs[2]:4.1f}\n"

        stats += "\n=== Probability Analysis ===\n\n"
        stats += "This shows: \"What % of games will I have X+ mana on turn Y?\"\n"
        stats += "Example: \"Turn 3: 5+ mana: 87.3%\" = 87.3% of games you'll have 5 or more mana on turn 3\n\n"

        for turn in [3, 5, 7]:
            if turn in results:
                vals = results[turn]
                stats += f"Turn {turn}:\n"
                stats += f"  {turn}+ mana: {sum(1 for v in vals if v >= turn) / len(vals) * 100:.1f}% (at least {turn} mana)\n"
                stats += f"  {turn-1}+ mana: {sum(1 for v in vals if v >= turn-1) / len(vals) * 100:.1f}% (at least {turn-1} mana)\n"
                stats += f"  {turn+1}+ mana: {sum(1 for v in vals if v >= turn+1) / len(vals) * 100:.1f}% (at least {turn+1} mana)\n\n"

        return stats

    def create_interface(self):
        """Create Gradio interface - Fixed for Gradio 6.0"""
        # Add custom CSS for header
        custom_css = """
        .header-deck-info {
            text-align: center;
            padding: 10px 15px;
            border-radius: 5px;
            margin-bottom: 10px;
            font-size: 15px;
            font-weight: 600;
            border: 1px solid #ddd;
        }
        """

        # Removed theme parameter - moved to launch()
        with gr.Blocks(title="MTG Mana Curve Simulator", css=custom_css) as app:
            with gr.Row():
                with gr.Column(scale=3):
                    gr.Markdown("# 🃏 MTG Mana Curve Simulator")
                with gr.Column(scale=1):
                    current_deck_header = gr.Markdown(
                        value="**📦 Currently Loaded:** None",
                        elem_classes="header-deck-info"
                    )

            with gr.Tabs():
                with gr.Tab("📥 Load Deck"):
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("### Load from Cache")
                            cached_dropdown = gr.Dropdown(choices=self.get_cached_decks(), label="Select Cached Deck", interactive=True)
                            with gr.Row():
                                load_cached_btn = gr.Button("Load Selected Deck", variant="primary")
                                delete_deck_btn = gr.Button("🗑️ Delete", variant="stop")

                            gr.Markdown("### Or Paste Decklist")
                            deck_name_input = gr.Textbox(label="Deck Name", placeholder="my_deck", value="my_deck")
                            decklist_input = gr.Textbox(
                                label="Decklist (Moxfield format: qty cardname)",
                                placeholder="1 Sol Ring\n18 Forest\n1 Cultivate\n...",
                                lines=6
                            )
                            load_pasted_btn = gr.Button("Load & Cache Deck", variant="primary")

                        with gr.Column():
                            gr.Markdown("### Deck Information")
                            deck_info_output = gr.HTML(
                                value="<pre style='background: #27272a; border: 1px solid #424242; border-radius: 4px; padding: 12px; font-size: 13px; line-height: 1.6; max-height: 500px; overflow-y: auto; color: #f4f4f5;'>No deck loaded.</pre>"
                            )

                with gr.Tab("🎲 Run Simulation"):
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("### Simulation Parameters")
                            num_sims_slider = gr.Slider(minimum=100, maximum=50000, value=10000, step=1000, label="Number of Simulations")
                            max_turns_slider = gr.Slider(minimum=1, maximum=20, value=10, step=1, label="Max Turns")

                            gr.Markdown("### Graph Type")
                            graph_type_radio = gr.Radio(
                                choices=["Standard", "Side-by-side Comparison", "Histogram", "Cumulative Distribution"],
                                value="Standard",
                                label="Select Graph Type"
                            )

                            gr.Markdown("### Display Options")
                            show_quantiles_check = gr.Checkbox(label="Show Quantiles (25%, 75%)", value=True)
                            show_percentiles_check = gr.Checkbox(label="Show 10th/90th Percentiles", value=False)
                            show_distribution_check = gr.Checkbox(label="Show Distribution Band (±1 std dev)", value=True)

                            gr.Markdown("### Card Type Filters")
                            gr.Markdown("*Select which card types to include in simulation*")
                            with gr.Row():
                                include_basic_lands = gr.Checkbox(label="Basic/Untapped Lands", value=True)
                                include_tapped_lands = gr.Checkbox(label="Tapped Lands", value=True)
                            with gr.Row():
                                include_mana_rocks = gr.Checkbox(label="Mana Rocks", value=True)
                                include_mana_creatures = gr.Checkbox(label="Mana Creatures", value=True)
                            with gr.Row():
                                include_ramp_spells = gr.Checkbox(label="Ramp Spells", value=True)
                                include_card_draw = gr.Checkbox(label="Card Draw", value=True)

                            run_sim_btn = gr.Button("🎲 Run Simulation", variant="primary", size="lg")

                        with gr.Column():
                            gr.Markdown("### Simulation Output")
                            sim_status = gr.Textbox(label="Status", lines=3, interactive=False)
                            filter_info = gr.Textbox(label="Filter Info", lines=3, interactive=False)

                            gr.Markdown("### 📊 Mana Curve Graph")
                            graph_image = gr.Image(
                                label="",
                                show_label=True,
                                type="filepath",
                                interactive=False
                            )

                    stats_output = gr.Textbox(label="Detailed Statistics", lines=20, interactive=False)

                with gr.Tab("📖 How It Works"):
                    gr.Markdown("""
# How the Simulator Works

## What We Track

The simulator tracks your **maximum mana production capacity** each turn - the total mana you CAN produce, not what's left after spending.

### Example Turn Sequence

**Turn 1:** Play Forest, cast Sol Ring (costs 1)
- **Result: 3 mana production** (1 land + Sol Ring producing 2)
- Sol Ring has no summoning sickness (it's an artifact!)

**Turn 2:** Play Forest
- **Result: 5 mana** (2 lands + Sol Ring)

**Turn 3:** Play Forest  
- **Result: 7 mana** (3 lands + Sol Ring)

**Turn 4:** Play Forest, cast Cultivate (costs 3), fetch 2 lands
- **Result: 8 mana** (4 old lands + Sol Ring + 2 fetched lands can tap immediately)

---

## Turn Structure

Each simulated turn follows this sequence:

1. **Untap Phase** - All permanents untap and can produce mana
2. **Draw Phase** - Draw one card
3. **Play Land** - Play one land per turn (prioritizes untapped over tapped lands)
4. **Cast Acceleration** - Intelligent AI makes optimal plays:
   - **Ramp spells first** (Cultivate, Nature's Lore - fetch lands from library)
   - **Cheap mana rocks** (Sol Ring, Arcane Signet - CMC ≤ 2)
   - **Mana creatures** (Llanowar Elves, Birds of Paradise - CMC ≤ 2)
   - **Expensive rocks** (Thran Dynamo - if nothing else to cast)
5. **Record Mana** - Count total mana production from all permanents

---

## Card Type Mechanics

### ✅ Lands
- **Basic lands** - Always enter untapped, produce 1 mana immediately
- **Tapped lands** - Enter tapped, can produce mana starting next turn
- **Conditional lands** (Sunken Hollow, Choked Estuary) - Check if you control required land types, enter untapped if condition met

### ✅ Mana Rocks
- **No summoning sickness** - Artifacts can tap the turn they enter!
- **Cost is paid** from available mana (Sol Ring costs 1, produces 2)
- Examples: Sol Ring, Arcane Signet, Signets, Talismans

### ✅ Mana Creatures  
- **Have summoning sickness** (unless they have haste)
- Can't tap the turn they enter
- Example: Llanowar Elves costs 1, produces 1 starting next turn

✅ **Ramp Spells**
- **Fetch lands** from library to battlefield and/or hand
- **Correctly tracks tapped vs untapped**
- Examples:
  - **Cultivate**: 1 land to battlefield **TAPPED** + 1 to hand
  - **Nature's Lore**: 1 land to battlefield **UNTAPPED**
  - **Rampant Growth**: 1 land to battlefield **TAPPED**
  - **Three Visits**: 1 land to battlefield **UNTAPPED**
  - **Skyshroud Claim**: 2 Forests to battlefield **UNTAPPED**

### ✅ Multi-Purpose Spells
- Cards with multiple effects (Kamahl's Druidic Vow, Growth Spiral)
- Detected and classified but simulation focuses on mana production

---

## What We DON'T Simulate

### ❌ Card Draw
Cards like Rhystic Study are detected but not simulated - would require complex opponent modeling

### ❌ Planeswalkers

**Not simulated** - Even mana-producing planeswalkers (Wrenn and Seven, Nissa, Garruk) are too complex:
- Loyalty abilities require choices
- Can be attacked/removed  
- Multiple activations per game
- Value varies based on board state

They're **detected and shown** in deck breakdown but don't affect mana production calculations.

### ❌ Color Requirements
Assumes you can always pay colored mana costs (doesn't track color fixing)

### ❌ Opponent Interaction
No removal, counterspells, combat, or opponent-dependent effects

---

## Why This Approach?

This gives you **realistic mana curves for goldfishing** (playing without interaction).

**Perfect for:**
- Testing if your deck can cast key spells on curve
- Comparing different mana base configurations  
- Analyzing ramp package effectiveness
- Understanding variance in your draws
- Identifying mana bottlenecks

**The simulation answers:** *"What's my maximum mana production capacity on turn X?"*

This is exactly what you need for deck analysis and optimization!

---

## Key Differences from Simple Land Counters

✅ Pays mana costs for artifacts and creatures  
✅ Casts ramp spells that fetch lands  
✅ Respects summoning sickness on creatures  
✅ Tracks mana production from all sources  
✅ Makes intelligent casting decisions

Unlike tools that just count lands in opening hand, this actually **simulates gameplay** with proper MTG rules!
                    """)

            load_cached_btn.click(
                fn=self.load_cached_deck_wrapper,
                inputs=[cached_dropdown],
                outputs=[deck_info_output, current_deck_header]
            )

            delete_deck_btn.click(
                fn=self.delete_deck,
                inputs=[cached_dropdown],
                outputs=[deck_info_output, current_deck_header, cached_dropdown]
            )

            load_pasted_btn.click(
                fn=self.load_pasted_deck_wrapper,
                inputs=[deck_name_input, decklist_input],
                outputs=[deck_info_output, current_deck_header]
            ).then(
                fn=lambda: gr.Dropdown(choices=self.get_cached_decks()),
                outputs=[cached_dropdown]
            )
            run_sim_btn.click(
                fn=self.run_simulation_with_progress,
                inputs=[
                    num_sims_slider, max_turns_slider,
                    show_quantiles_check, show_percentiles_check, show_distribution_check,
                    include_basic_lands, include_tapped_lands, include_mana_rocks,
                    include_mana_creatures, include_ramp_spells, include_card_draw,
                    graph_type_radio
                ],
                outputs=[sim_status, stats_output, filter_info, graph_image]
            )

        return app

    def launch(self):
        """Launch the web interface on port 7860"""
        import os

        interface = self.create_interface()

        # Get configuration from environment variables (for Docker)
        server_name = os.environ.get('GRADIO_SERVER_NAME', '127.0.0.1')
        port = int(os.environ.get('GRADIO_SERVER_PORT', '7860'))

        print(f"🚀 Starting MTG Mana Curve Simulator on port {port}...")
        print(f"📍 Server: {server_name}:{port}")
        if server_name == "0.0.0.0":
            print(f"📍 Access from: http://YOUR_DOMAIN:{port}")
        else:
            print(f"📍 Open browser to: http://{server_name}:{port}")

        interface.launch(share=False, server_name=server_name, server_port=port)


if __name__ == "__main__":
    print("=" * 60)
    print("MTG Mana Curve Simulator - Web GUI")
    print("=" * 60)
    app = WebGUI()
    app.launch()

