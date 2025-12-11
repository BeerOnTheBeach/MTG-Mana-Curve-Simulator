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
from models.card import (BasicLand, TappedLand, ManaRock,
                         ManaCreature, RampSpell, CardDrawSpell)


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

    def load_cached_deck(self, deck_name: str):
        """Load a cached deck."""
        if not deck_name:
            return "❌ Please select a deck.", None

        try:
            self.current_deck = self.deck_loader.load_from_cache(deck_name)
            if self.current_deck is None:
                return f"❌ Deck '{deck_name}' not found in cache.", None

            info = self.get_deck_info()
            return f"✅ Loaded deck: {deck_name}\n\n{info}", deck_name
        except Exception as e:
            return f"❌ Error loading deck: {e}", None

    def load_pasted_deck(self, deck_name: str, decklist_text: str):
        """Load deck from pasted text with progress feedback."""
        if not deck_name or not deck_name.strip():
            return "❌ Please enter a deck name.", None

        if not decklist_text or not decklist_text.strip():
            return "❌ Please paste a valid decklist.", None

        try:
            # Clean deck name (remove any special characters)
            deck_name = deck_name.strip().replace(" ", "_")

            # Check if already cached
            cached_deck = self.deck_loader.load_from_cache(deck_name)
            if cached_deck is not None:
                self.current_deck = cached_deck
                info = self.get_deck_info()
                return f"✅ Loaded from cache: {deck_name}\n\n{info}", deck_name

            # Not cached - need to fetch from Scryfall
            # Parse the decklist first to count cards
            lines = [line.strip() for line in decklist_text.split('\n') if line.strip()]
            card_count = len([l for l in lines if l and not l.startswith('#')])

            initial_message = f"⏳ Loading deck: {deck_name}\n"
            initial_message += f"📝 Found {card_count} unique cards\n"
            initial_message += f"🌐 Fetching data from Scryfall API...\n"
            initial_message += f"⚠️ This may take 30-60 seconds for uncached decks\n\n"
            initial_message += "Please wait..."

            # Save directly with user's chosen name (no temp_ prefix)
            input_file = f"inputs/{deck_name}"
            with open(input_file, "w", encoding="utf-8") as f:
                f.write(decklist_text)

            # This will take time - show initial feedback
            yield initial_message, None

            # Load and fetch from Scryfall
            self.current_deck = self.deck_loader.load_deck_from_file(deck_name)

            # Clean up input file after loading (deck is now cached in decks/)
            os.remove(input_file)

            info = self.get_deck_info()
            return f"✅ Successfully loaded and cached: {deck_name}\n\n{info}", deck_name

        except Exception as e:
            import traceback
            return f"❌ Error loading deck: {e}\n\n{traceback.format_exc()}", None

    def get_deck_info(self) -> str:
        """Get formatted deck information."""
        if not self.current_deck:
            return "No deck loaded."

        info = f"=== Deck: {self.current_deck.name} ===\n\n"
        info += f"Total cards: {len(self.current_deck)}\n"
        info += f"Unique cards: {len(self.current_deck.cards)}\n\n"

        lands = self.current_deck.get_lands()
        info += f"Lands: {sum(card.qty for card in lands)}\n"

        mana_sources = self.current_deck.get_mana_sources()
        info += f"Total mana sources: {sum(card.qty for card in mana_sources)}\n\n"

        info += "=== Card Type Breakdown ===\n"
        type_counts = {
            "Basic/Untapped Lands": 0,
            "Tapped Lands": 0,
            "Mana Rocks": 0,
            "Mana Creatures": 0,
            "Ramp Spells": 0,
            "Card Draw": 0,
            "Other": 0
        }

        for card in self.current_deck.cards:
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

        for card_type, count in type_counts.items():
            if count > 0:
                info += f"  {card_type}: {count}\n"

        return info

    def filter_deck_by_card_types(self, include_basic_lands, include_tapped_lands,
                                   include_mana_rocks, include_mana_creatures,
                                   include_ramp_spells, include_card_draw):
        """Create a filtered deck based on selected card types."""
        if not self.current_deck:
            return None

        from copy import deepcopy
        filtered_deck = Deck(name=self.current_deck.name, output_dir=self.output_dir)

        for card in self.current_deck.cards:
            include = False

            if isinstance(card, BasicLand) and include_basic_lands:
                include = True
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
            elif not isinstance(card, (BasicLand, TappedLand, ManaRock, ManaCreature, RampSpell, CardDrawSpell)):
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

            status_msg = f"✅ Simulation complete! Ran {num_sims:,} games.\n💾 Saved to: {output_file}\n\n{filter_info}"
            return status_msg, fig, stats, filter_info, output_file

        except Exception as e:
            import traceback
            return f"❌ Simulation error: {e}\n{traceback.format_exc()}", None, None, None, None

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
        for turn in [3, 5, 7]:
            if turn in results:
                vals = results[turn]
                stats += f"Turn {turn}:\n"
                stats += f"  {turn}+ mana: {sum(1 for v in vals if v >= turn) / len(vals) * 100:.1f}%\n"
                stats += f"  {turn-1}+ mana: {sum(1 for v in vals if v >= turn-1) / len(vals) * 100:.1f}%\n"
                stats += f"  {turn+1}+ mana: {sum(1 for v in vals if v >= turn+1) / len(vals) * 100:.1f}%\n\n"

        return stats

    def create_interface(self):
        """Create Gradio interface - Fixed for Gradio 6.0"""
        # Removed theme parameter - moved to launch()
        with gr.Blocks(title="MTG Mana Curve Simulator") as app:
            gr.Markdown("# 🃏 MTG Mana Curve Simulator")

            with gr.Tabs():
                with gr.Tab("📥 Load Deck"):
                    with gr.Row():
                        with gr.Column():
                            gr.Markdown("### Load from Cache")
                            cached_dropdown = gr.Dropdown(choices=self.get_cached_decks(), label="Select Cached Deck", interactive=True)
                            load_cached_btn = gr.Button("Load Selected Deck", variant="primary")

                            gr.Markdown("### Or Paste Decklist")
                            deck_name_input = gr.Textbox(label="Deck Name", placeholder="my_deck", value="my_deck")
                            decklist_input = gr.Textbox(label="Decklist (Moxfield format: qty cardname)", placeholder="1 Sol Ring\n18 Forest\n1 Cultivate\n...", lines=10)
                            load_pasted_btn = gr.Button("Load & Cache Deck", variant="primary")

                        with gr.Column():
                            deck_info_output = gr.Textbox(label="Deck Information", lines=20, interactive=False)

                    current_deck_display = gr.Textbox(label="Currently Loaded Deck", value="None", interactive=False)

                with gr.Tab("🎲 Run Simulation"):
                    # Show currently loaded deck at top
                    current_deck_sim = gr.Textbox(
                        label="📦 Currently Loaded Deck",
                        value="None - Please load a deck first",
                        interactive=False,
                        lines=1
                    )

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
                            sim_status = gr.Textbox(label="Status", lines=3, interactive=False)
                            filter_info = gr.Textbox(label="Filter Info", lines=3, interactive=False)
                            graph_output = gr.Plot(label="Mana Curve (Interactive)", show_label=True)

                            gr.Markdown("### 📥 High-Resolution Export")
                            gr.Markdown("*Click image below to open in fullscreen*")
                            graph_image = gr.Image(label="High-Res Graph (Click to Enlarge)", show_label=True, type="filepath")

                    stats_output = gr.Textbox(label="Detailed Statistics", lines=20, interactive=False)

            load_cached_btn.click(
                fn=self.load_cached_deck,
                inputs=[cached_dropdown],
                outputs=[deck_info_output, current_deck_display]
            ).then(
                fn=lambda x: x,  # Copy the deck name to simulation tab
                inputs=[current_deck_display],
                outputs=[current_deck_sim]
            )

            load_pasted_btn.click(
                fn=self.load_pasted_deck,
                inputs=[deck_name_input, decklist_input],
                outputs=[deck_info_output, current_deck_display]
            ).then(
                fn=lambda: gr.Dropdown(choices=self.get_cached_decks()),
                outputs=[cached_dropdown]
            ).then(
                fn=lambda x: x,  # Copy the deck name to simulation tab
                inputs=[current_deck_display],
                outputs=[current_deck_sim]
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
                outputs=[sim_status, graph_output, stats_output, filter_info, graph_image]
            )

        return app

    def launch(self):
        """Launch the web interface - Auto-finds free port"""
        import os

        interface = self.create_interface()

        # Get configuration from environment variables (for Docker)
        server_name = os.environ.get('GRADIO_SERVER_NAME', '127.0.0.1')
        base_port = int(os.environ.get('GRADIO_SERVER_PORT', '7860'))

        # Try ports starting from base_port
        for port in range(base_port, base_port + 10):
            try:
                print(f"🚀 Starting MTG Mana Curve Simulator on port {port}...")
                print(f"📍 Server: {server_name}:{port}")
                if server_name == "0.0.0.0":
                    print("📍 Access from: http://YOUR_DOMAIN:{port}")
                else:
                    print(f"📍 Open browser to: http://{server_name}:{port}")
                interface.launch(share=False, server_name=server_name, server_port=port)
                break
            except OSError:
                if port == base_port + 9:
                    print(f"❌ Could not find free port ({base_port}-{base_port + 9})")
                    raise
                continue


if __name__ == "__main__":
    print("=" * 60)
    print("MTG Mana Curve Simulator - Web GUI")
    print("=" * 60)
    app = WebGUI()
    app.launch()

