# MTG Mana Curve Simulator

Analyze your Magic: The Gathering deck's mana curve through **realistic Monte Carlo simulation**.

## Features

- 🎲 **Realistic simulation** - Actually plays mana rocks, casts ramp spells, and uses mana creatures
- 🔍 Automatic card classification (lands, rocks, ramp, creatures, etc.)
- 💾 Smart caching with Scryfall API
- 📊 Multiple graph types (standard, histogram, cumulative, side-by-side)
- 🎛️ Card type filters - Test scenarios (deck without rocks, land-only, etc.)
- 🖥️ Modern web GUI with Gradio

## What Makes This Special?

**Realistic Gameplay Simulation:**

The simulator tracks your **maximum mana production capacity** each turn - the total mana you CAN produce, not what's left after spending.

**Example:**
- Turn 1: Forest, cast Sol Ring → **3 mana** (1 land + Sol Ring taps immediately - no summoning sickness!)
- Turn 2: Forest → **5 mana** (2 lands + Sol Ring)
- Turn 3: Forest → **7 mana** (3 lands + Sol Ring)
- Turn 4: Forest, cast Cultivate (costs 3), fetch 2 lands → **6 mana** (4 old lands + Sol Ring + 1 tapped fetched land)
- Turn 5: Play land from hand → **8 mana** (5 untapped lands + Sol Ring + 1 previously tapped land)

The curve shows your **spending power** each turn, even if you use some mana to cast rocks or ramp.

**Key mechanics:**
- ✅ Artifacts (mana rocks) can tap immediately - no summoning sickness
- ✅ Creatures have summoning sickness (unless haste)
- ✅ Lands enter untapped (unless specified)
- ✅ Ramp spells fetch lands that enter tapped the turn they're played

Unlike simple land counters, this simulator actually:
- ✅ Pays mana costs for artifacts and creatures
- ✅ Casts ramp spells that fetch lands
- ✅ Respects summoning sickness on creatures
- ✅ Tracks floating mana throughout turns
- ✅ Makes intelligent casting decisions

## Quick Start

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run web GUI
python web_gui.py

# Or run CLI
python main.py
```

### Docker Deployment

```bash
# Build and run
docker-compose up -d --build

# View logs
docker-compose logs -f

# Stop
docker-compose down
```

## Usage

### Web GUI (Recommended)

1. **Load a deck** - Select cached deck or paste new decklist
   - Cached decks load instantly
   - New decks show progress while fetching from Scryfall (30-60 seconds)
2. **Configure simulation** - Set number of runs (100-50,000)
3. **Choose graph type** - Standard, Histogram, Cumulative, or Side-by-side
4. **Filter card types** - Test scenarios (without rocks, land-only, etc.)
5. **Run simulation** - See realistic mana progression
6. **View results**:
   - Interactive plot for quick viewing
   - High-resolution image (click to open fullscreen)
   - Detailed statistics and probability analysis

Current deck is displayed in both tabs for easy reference.

### Deck Format (Moxfield Export)

```
1 Sol Ring
18 Forest
1 Cultivate
1 Command Tower
1 Arcane Signet
```

### Graph Types

- **Standard** - Traditional line graph with average/median
- **Side-by-side Comparison** - 3 views at once (curve, histogram, cumulative)
- **Histogram** - Distribution for turns 3-8
- **Cumulative Distribution** - Percentile curves over time

### Card Type Filters

Test "what if" scenarios:
- Uncheck "Mana Rocks" - See deck without artifacts
- Uncheck "Ramp Spells" - No Cultivate/Nature's Lore
- Check only "Basic Lands" + "Tapped Lands" - Pure land curve
- All checked - Full realistic simulation

## Project Structure

```
ManaCurve/
├── models/           # Card classes, Deck, GameState
├── services/         # DeckLoader, CardClassifier
├── simulation/       # ManaSimulator with intelligent AI
├── visualization/    # ManaPlotter for statistics
├── inputs/           # Deck list files (Moxfield format)
├── decks/            # Cached JSON files from Scryfall
├── outputs/          # Generated graphs
├── web_gui.py        # Web GUI (Gradio)
├── main.py           # CLI version
├── Dockerfile        # Docker container
└── docker-compose.yml # Docker compose config
```

## Deployment to Server

### Prerequisites
- Server with Docker installed
- Domain name (optional)

### Deploy with Docker Compose

```bash
# 1. Clone/upload your repo to server
git clone your-repo-url /var/www/vhosts/yourdomain.com/mtg-simulator
cd /var/www/vhosts/yourdomain.com/mtg-simulator

# 2. Start with Docker Compose
docker-compose up -d --build

# 3. Access at http://your-server:7860
```

### Configure Apache Reverse Proxy (Plesk)

**Step 1: Enable Apache modules (SSH):**
```bash
sudo a2enmod proxy proxy_http proxy_wstunnel rewrite
sudo systemctl restart apache2
```

**Step 2: Configure in Plesk**

In Plesk → Domain → Apache & nginx Settings → Additional directives for HTTP and HTTPS:

```apache
ProxyPreserveHost On
ProxyRequests Off

# Websocket support (important for Gradio)
RewriteEngine On
RewriteCond %{HTTP:Connection} Upgrade [NC]
RewriteCond %{HTTP:Upgrade} websocket [NC]
RewriteRule /(.*) ws://127.0.0.1:7860/$1 [P,L]

# Standard HTTP proxying
ProxyPass / http://127.0.0.1:7860/
ProxyPassReverse / http://127.0.0.1:7860/
```

Enable SSL → Apply → Access at `https://yourdomain.com`

*Note: Add the same directives to both HTTP and HTTPS sections*

### Environment Variables

Configure in `docker-compose.yml`:
- `GRADIO_SERVER_NAME=0.0.0.0` - Listen on all interfaces
- `GRADIO_SERVER_PORT=7860` - Port number

## Supported Card Types

✅ **Fully Simulated:**
- Basic & untapped lands (Forest, Command Tower)
- **Conditional lands** (Sunken Hollow, Choked Estuary - checks battlefield for required land types)
- Tapped lands (always enters tapped)
- Mana rocks (Sol Ring, Arcane Signet, Talismans)
- Mana creatures (Llanowar Elves, Birds of Paradise)
- Ramp spells (Cultivate, Nature's Lore, Kodama's Reach)
- **Multi-purpose spells** (Kamahl's Druidic Vow, Growth Spiral - ramp+draw combos)

✅ **Detected But Not Simulated:**
- Card draw spells (Rhystic Study, Harmonize, etc.)
- **Planeswalkers** (detected and classified but too complex for mana simulation)
  - Even planeswalkers that ramp (like Wrenn and Seven, Nissa) aren't simulated
  - Reason: Loyalty abilities, survival, multiple options make them unpredictable
  - They're shown in deck breakdown as "Card Draw" or "Other" categories

### Examples of Cards We Handle:

**Lands:**
- Basic: Forest, Island, Swamp, Mountain, Plains
- Untapped: Command Tower, Exotic Orchard
- Conditional: Sunken Hollow, Smoldering Marsh, Choked Estuary
- Tapped: Temple of Mystery, Guildgate cycle

**Mana Rocks:**
- Sol Ring (costs 1, produces 2)
- Arcane Signet, Signets, Talismans
- Chromatic Lantern, Coalition Relic
- Worn Powerstone, Thran Dynamo

**Mana Creatures:**
- Llanowar Elves, Fyndhorn Elves, Elvish Mystic
- Birds of Paradise
- Noble Hierarch
- Any creature with "{T}: Add [mana]"

**Ramp Spells:**
- Cultivate, Kodama's Reach (2 lands: 1 to battlefield **tapped**, 1 to hand)
- Nature's Lore, Three Visits (1 land to battlefield **untapped**)
- Rampant Growth, Farseek (1 land to battlefield **tapped**)
- Skyshroud Claim (2 Forests to battlefield **untapped**)

**Multi-Purpose:**
- Kamahl's Druidic Vow (ramp lands + creatures/planeswalkers)
- Growth Spiral (draw + play extra land)
- Uro, Titan of Nature's Wrath (draw + ramp + life)
- Nissa, Vastwood Seer // Nissa, Sage Animist (search for land)

### Cards We DON'T Simulate (Yet):

❌ **Too Complex:**
- Planeswalkers (loyalty abilities, survival, choices)
- Modal spells with charm effects
- Cascade, Storm, and other stack mechanics
- X-cost spells (variable effects)

❌ **Require Opponent Modeling:**
- Rhystic Study, Mystic Remora (opponent-dependent draw)
- Smothering Tithe (opponent-dependent treasures)
- Opposition Agent (opponent-dependent effects)

❌ **Not Implemented Yet:**
- Treasure tokens / token generation
- Land untap effects (Gaea's Cradle, Cabal Coffers)
- Rituals (Dark Ritual, Seething Song)
- Cost reduction (Emerald Medallion, Herald's Horn)
- Mana doublers (Mana Reflection, Caged Sun)

## How It Works

### Simulation Approach

**What We Track:** Maximum mana production capacity each turn (not floating mana after spending)

**Turn Structure:**
1. **Untap** - All permanents untap and can produce mana
2. **Draw** - Draw one card
3. **Play land** - Play one land per turn (untapped lands prioritized)
4. **Cast acceleration** - Intelligent AI casts ramp/rocks/dorks:
   - **Ramp spells first** (Cultivate → fetch 2 lands)
   - **Cheap mana rocks** (Sol Ring, Arcane Signet)
   - **Mana creatures** (Llanowar Elves)
   - **Expensive rocks** (if nothing else to cast)
5. **Record total mana** - Count all permanents that can produce mana

### What We Simulate

✅ **Lands:**
- Basic lands (always untapped)
- Tapped lands (enters tapped, produce mana next turn)
- Conditional lands (Sunken Hollow - checks if you control required types)

✅ **Mana Rocks:**
- No summoning sickness - produce mana immediately
- Cost is paid from available mana
- Example: Sol Ring costs 1, produces 2

✅ **Mana Creatures:**
- Have summoning sickness (unless haste)
- Can't tap the turn they enter
- Example: Llanowar Elves costs 1, produces 1 (starting next turn)

✅ **Ramp Spells:**
- Fetch lands from library to battlefield and/or hand
- **Tracks whether lands enter tapped or untapped**
- Examples:
  - Cultivate: Fetch 1 land to battlefield **tapped** + 1 to hand
  - Nature's Lore: Fetch 1 land to battlefield **untapped**
  - Rampant Growth: Fetch 1 land to battlefield **tapped**
  - Three Visits: Fetch 1 land to battlefield **untapped** (same as Nature's Lore)

### What We Don't Simulate

❌ **Card Draw:** Cards like Rhystic Study are detected but not simulated (would need complex opponent modeling)

❌ **Planeswalkers:** Too complex - loyalty abilities, multiple activations, survival

❌ **Color Requirements:** Assumes you can always pay mana costs (doesn't track colored mana)

❌ **Opponent Interaction:** No removal, counterspells, or combat

### Why This Approach?

This gives you **realistic mana curves** for goldfishing (playing without interaction). Perfect for:
- Testing if your deck can cast key spells on curve
- Comparing different mana base configurations
- Analyzing ramp package effectiveness
- Understanding variance in your draws

The simulation answers: **"What's my maximum mana production capacity on turn X?"**

### Intelligent Simulation AI

Each turn:
1. Untap and draw
2. Play land (prioritize untapped over tapped)
3. **Cast ramp spells** (fetch lands from library)
4. **Play cheap mana rocks** (CMC ≤2)
5. **Play mana creatures** (CMC ≤2)
6. **Play expensive rocks** (CMC >2)
7. Calculate total mana available

### Card Classification

Automatically detects:
- Basic lands by name
- Tapped lands from oracle text ("enters tapped")
- Conditional lands ("enters tapped unless you control...")
- Mana rocks from artifacts with "{T}: Add"
- Ramp spells from "search your library for.*land"
- Summoning sickness and haste
- Mana production amounts (Sol Ring produces 2, etc.)

## Development

Built with clean OOP architecture:
- **Models**: Card hierarchy (7 types), Deck, GameState
- **Services**: DeckLoader (Scryfall API), CardClassifier
- **Simulation**: ManaSimulator with intelligent AI
- **GUI**: Gradio web interface

## Requirements

- Python 3.10+
- gradio
- matplotlib
- scrython (Scryfall API wrapper)

## Management Commands

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# Restart
docker-compose restart

# View logs
docker-compose logs -f

# Update
git pull && docker-compose up -d --build

# Backup cached decks
tar -czf backup-$(date +%Y%m%d).tar.gz decks/ outputs/
```



