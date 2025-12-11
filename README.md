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
- Turn 4: Forest, cast Cultivate (costs 3), fetch 2 lands → **8 mana** (4 untapped lands + Sol Ring + 2 fetched lands enter tapped)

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

- ✅ Basic & untapped lands (Forest, Command Tower)
- ✅ Tapped lands (enters tapped detection)
- ✅ Mana rocks (Sol Ring, Arcane Signet, Talismans)
- ✅ Mana creatures (Llanowar Elves, Birds of Paradise)
- ✅ Ramp spells (Cultivate, Nature's Lore, Kodama's Reach)
- ✅ Card draw spells (detected but not simulated yet)

## How It Works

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
- Mana rocks from artifacts with "{T}: Add"
- Ramp spells from "search your library for.*land"
- Summoning sickness and haste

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

## Examples

**Test impact of mana rocks:**
1. Load deck with rocks
2. Run simulation → Note turn 5 average
3. Uncheck "Mana Rocks" filter
4. Run again → Compare averages

**Compare acceleration methods:**
1. All enabled → Full power
2. Only "Ramp Spells" → See ramp impact
3. Only "Mana Rocks" → See rocks impact
4. Only "Basic Lands" → Baseline

## Troubleshooting

**Container won't start:**
```bash
docker-compose logs
```

**Can't access from web:**
- Check container: `docker-compose ps`
- Test locally: `curl http://localhost:7860`
- Verify nginx config in Plesk

**Simulation seems slow:**
- Reduce number of simulations (1000 for testing)
- Default 10,000 is good for accurate results

## License

MIT

---

**Ready to analyze your decks!** 🃏📊
 

