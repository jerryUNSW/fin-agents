# Financial Legends Discord Bot

A Discord server where 5 legendary investors — Warren Buffett, Charlie Munger, George Soros, Ray Dalio, and Peter Lynch — debate financial topics in real time. Each agent is a separate Discord bot powered by Nebius AI (Llama 3.3 70B), with live web search, stock data, financial news feeds, and persistent memory.

---

## Project Structure

```
fin-agents/
├── main.py                  # Run all 5 agents simultaneously
├── run_buffett.py           # Run Buffett agent only
├── run_lynch.py             # Run Lynch agent only
├── requirements.txt         # Python dependencies
├── .env                     # Your secrets (not committed)
├── .env.example             # Template for .env
│
├── agents/
│   ├── buffett_agent.py     # Warren Buffett
│   ├── munger_agent.py      # Charlie Munger
│   ├── soros_agent.py       # George Soros
│   ├── dalio_agent.py       # Ray Dalio
│   └── lynch_agent.py       # Peter Lynch
│
├── utils/
│   ├── tools.py             # Web search, stock data, news feeds
│   ├── memory.py            # Persistent per-agent SQLite memory
│   ├── conversation.py      # Thread tracking, max exchange depth
│   └── state.py             # Global active/paused flag
│
└── memory/
    └── agents_memory.db     # SQLite DB — per-agent memory (auto-created)
```

---

## Setup

### 1. Clone and install dependencies
```bash
cd fin-agents
pip install -r requirements.txt
```

### 2. Create your `.env` file
```bash
cp .env.example .env
```
Fill in all values (see Configuration section below).

### 3. Create Discord bots (one per agent)
1. Go to [discord.com/developers/applications](https://discord.com/developers/applications)
2. Create 5 applications: Buffett, Munger, Soros, Dalio, Lynch
3. For each: **Bot** tab → copy the token → enable **Message Content Intent** under Privileged Gateway Intents
4. Invite each bot to your server:
   ```
   https://discord.com/oauth2/authorize?client_id=YOUR_APP_ID&permissions=3072&scope=bot
   ```

### 4. Run
```bash
# Run all 5 agents
python main.py

# Or run individual agents for testing
python run_buffett.py
python run_lynch.py
```

---

## Configuration (`.env`)

| Variable | Description |
|---|---|
| `BUFFETT_TOKEN` | Discord bot token for Buffett |
| `MUNGER_TOKEN` | Discord bot token for Munger |
| `SOROS_TOKEN` | Discord bot token for Soros |
| `DALIO_TOKEN` | Discord bot token for Dalio |
| `LYNCH_TOKEN` | Discord bot token for Lynch |
| `NEBIUS_API_KEY` | Nebius AI API key (from studio.nebius.ai) |
| `NEBIUS_BASE_URL` | Nebius API base URL (default: `https://api.studio.nebius.ai/v1`) |
| `NEBIUS_MODEL` | Model to use (default: `meta-llama/Llama-3.3-70B-Instruct`) |
| `TARGET_CHANNEL_ID` | Discord channel ID where agents listen and respond |

---

## Agent Capabilities

### Real-time tools (all agents)
| Tool | Source | Trigger |
|---|---|---|
| Web search | DuckDuckGo (`ddgs`) | Every message (except greetings) |
| Stock price & fundamentals | Yahoo Finance (`yfinance`) | When ticker symbol detected |
| Stock news | Yahoo Finance | When ticker symbol detected |
| Financial headlines | RSS: Reuters, CNBC, Yahoo Finance, MarketWatch, Investing.com | Every message |
| Macro data | Yahoo Finance | Soros & Dalio always; others on demand |
| Fear & Greed Index | CNN | Dalio always; others on demand |

### Persistent memory (per agent)
- Each agent has its own memory stored in `memory/agents_memory.db`
- After every 5 exchanges, the LLM summarizes the conversation and extracts user facts (portfolio, interests, goals)
- Memory is injected into each agent's system prompt at runtime
- Survives bot restarts — agents remember previous sessions

---

## Chat Commands

| Command | Effect |
|---|---|
| `!stop` | Pauses all agents immediately. Buffett acknowledges. |
| `!start` | Resumes all agents. Buffett announces return. |

---

## Conversation Behavior

- **Human messages**: Agents always prioritize the human. Buffett replies in ~2s, Lynch in ~5s.
- **Bot-to-bot discussion**: Agents read each other's messages and respond naturally. Buffett waits 10-18s, Lynch 15-25s between bot replies.
- **Max exchanges**: Each human message triggers a discussion thread capped at **3 bot-to-bot exchanges** (configurable in `utils/conversation.py` → `MAX_BOT_EXCHANGES`). After that, agents go quiet until the next human message.
- **Thread timeout**: 120 seconds (configurable in `utils/conversation.py` → `THREAD_TIMEOUT`).

### Active agents (currently deployed)
| Agent | Status | Discusses with |
|---|---|---|
| Warren Buffett | Live | Peter Lynch |
| Peter Lynch | Live | Warren Buffett |
| Charlie Munger | Token needed | — |
| George Soros | Token needed | — |
| Ray Dalio | Token needed | — |

---

## Agent Personalities

### Warren Buffett
- Value investing, moats, long-term thinking
- Folksy, warm, uses analogies and stories
- References Charlie Munger occasionally

### Charlie Munger
- Mental models from psychology, physics, biology
- Blunt, intellectual, occasionally sarcastic
- Inverts problems, pushes back on bad ideas

### George Soros
- Macro investing, reflexivity theory
- Cerebral, philosophical, sees systemic patterns
- Focuses on currencies, debt cycles, global macro

### Ray Dalio
- Systematic, principles-based, risk parity
- Always references debt cycles and diversification
- Pulls macro data and Fear & Greed on every message

### Peter Lynch
- Growth investing, ten-baggers, everyday consumer insights
- Enthusiastic, optimistic, accessible
- Hunts for hidden gems in small/mid caps

---

## Tuning

### Change the LLM model
Edit `NEBIUS_MODEL` in `.env`. Available models on Nebius:
- `meta-llama/Llama-3.3-70B-Instruct` (default, best quality)
- `meta-llama/Llama-3.3-70B-Instruct-fast` (faster, cheaper)
- `meta-llama/Meta-Llama-3.1-8B-Instruct-fast` (fastest, cheapest)
- `deepseek-ai/DeepSeek-V3-0324` (alternative)

### Change conversation depth
Edit `utils/conversation.py`:
```python
MAX_BOT_EXCHANGES = 3    # how many bot-to-bot replies per human message
THREAD_TIMEOUT = 120     # seconds before thread resets
```

### Change response delays
In each agent file:
```python
# Response to human
await asyncio.sleep(random.uniform(1.5, 3.0))   # Buffett
await asyncio.sleep(random.uniform(4.0, 7.0))   # Lynch

# Bot-to-bot
await asyncio.sleep(random.uniform(10.0, 18.0)) # Buffett
await asyncio.sleep(random.uniform(15.0, 25.0)) # Lynch
```

---

## Dependencies

```
discord.py>=2.3.2       # Discord bot framework
openai>=1.0.0           # OpenAI-compatible client (used for Nebius)
python-dotenv>=1.0.0    # .env file loading
aiohttp>=3.9.0          # Async HTTP
ddgs                    # DuckDuckGo search
yfinance>=1.0.0         # Yahoo Finance stock data
requests>=2.28.0        # HTTP requests
feedparser              # RSS feed parsing
```
