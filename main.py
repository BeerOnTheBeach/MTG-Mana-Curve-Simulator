"""MTG Deck Importer & Mana Curve Simulator - Refactored OOP Version."""
from services import DeckLoader
from simulation import ManaSimulator
from visualization import ManaPlotter


def main():
    """Main entry point for the application."""
    print("=== MTG Deck Importer & Mana Simulator ===")
    print("Object-Oriented Design v2.0\n")

    # Get deck filename from user
    filename = input("Enter deck filename (in /inputs): ")

    try:
        # Initialize services
        deck_loader = DeckLoader(input_dir="inputs", output_dir="decks")

        # Load deck (from cache or Scryfall)
        deck = deck_loader.load_deck_from_file(filename)

        # Print deck statistics
        ManaPlotter.print_deck_stats(deck)

        # Run simulations
        sims = 10000
        max_turn = 10

        print(f"\nRunning {sims} simulations (turns 1–{max_turn})...")
        simulator = ManaSimulator(deck)
        results = simulator.run_simulations(num_simulations=sims, max_turn=max_turn)

        # Visualize results
        ManaPlotter.plot_mana_curve(results, deck.name)

        print("\n✔ Done.")

    except FileNotFoundError as e:
        print(f"❌ {e}")
    except Exception as e:
        print(f"❌ Error: {e}")
        raise


if __name__ == "__main__":
    main()
