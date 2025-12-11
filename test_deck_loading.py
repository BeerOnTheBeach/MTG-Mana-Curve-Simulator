#!/usr/bin/env python3
"""Diagnostic script to test deck loading functionality."""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from services import DeckLoader

def test_deck_loading():
    """Test deck loading with detailed output."""
    print("=" * 60)
    print("DECK LOADING DIAGNOSTIC TEST")
    print("=" * 60)

    loader = DeckLoader()

    # Test 1: Check directories
    print("\n1. Checking directories...")
    for dir_name in ['decks', 'inputs', 'outputs']:
        exists = os.path.exists(dir_name)
        print(f"   {dir_name}: {'✓ EXISTS' if exists else '✗ MISSING'}")
        if exists:
            contents = os.listdir(dir_name)
            print(f"      Contents: {len(contents)} items")
            if dir_name == 'decks':
                json_files = [f for f in contents if f.endswith('.json')]
                print(f"      JSON files: {json_files}")

    # Test 2: Check cached decks
    print("\n2. Cached decks available:")
    decks_dir = 'decks'
    if os.path.exists(decks_dir):
        json_files = [f[:-5] for f in os.listdir(decks_dir) if f.endswith('.json')]
        for deck_name in json_files:
            print(f"   - {deck_name}")

    # Test 3: Try loading a cached deck
    print("\n3. Testing cached deck loading...")
    if json_files:
        test_deck = json_files[0]
        print(f"   Loading: {test_deck}")
        try:
            deck = loader.load_from_cache(test_deck)
            if deck:
                print(f"   ✓ SUCCESS: Loaded {len(deck.cards)} unique cards")
            else:
                print(f"   ✗ FAILED: load_from_cache returned None")
        except Exception as e:
            print(f"   ✗ ERROR: {e}")
            import traceback
            traceback.print_exc()
    else:
        print("   ⚠️ No cached decks to test")

    # Test 4: Test parsing a decklist string
    print("\n4. Testing decklist parsing...")
    sample_deck = """1 Sol Ring
1 Arcane Signet
10 Forest
1 Cultivate"""

    try:
        cards_list = loader.parse_decklist_string(sample_deck)
        print(f"   ✓ Parsed {len(cards_list)} cards")
        for card in cards_list:
            print(f"      {card['qty']}x {card['name']}")
    except Exception as e:
        print(f"   ✗ ERROR: {e}")

    # Test 5: Test Scryfall API access
    print("\n5. Testing Scryfall API access...")
    try:
        card_data = loader.fetch_card_data("Sol Ring")
        if card_data:
            print(f"   ✓ SUCCESS: Fetched {card_data['name']}")
        else:
            print(f"   ✗ FAILED: fetch_card_data returned None")
    except Exception as e:
        print(f"   ✗ ERROR: {e}")
        import traceback
        traceback.print_exc()

    print("\n" + "=" * 60)
    print("DIAGNOSTIC TEST COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    test_deck_loading()

