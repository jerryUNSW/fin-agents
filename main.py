"""
main.py — Runs all 5 financial legend agents concurrently.

Each agent is a separate Discord bot with its own token.
They all listen to the same channel and respond independently.

Setup:
  1. Copy .env.example to .env and fill in your tokens + API key
  2. pip install -r requirements.txt
  3. python main.py
"""

import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI

from agents.buffett_agent import BuffettAgent
from agents.munger_agent import MungerAgent
from agents.soros_agent import SorosAgent
from agents.dalio_agent import DalioAgent
from agents.lynch_agent import LynchAgent

load_dotenv()


def get_nebius_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=os.environ["NEBIUS_API_KEY"],
        base_url=os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.ai/v1"),
    )


async def run_agent(agent, token: str, name: str):
    try:
        await agent.start(token)
    except Exception as e:
        print(f"[{name}] Error: {e}")


async def main():
    # Validate required env vars
    required = [
        "BUFFETT_TOKEN", "MUNGER_TOKEN", "SOROS_TOKEN",
        "DALIO_TOKEN", "LYNCH_TOKEN",
        "NEBIUS_API_KEY", "TARGET_CHANNEL_ID",
    ]
    missing = [k for k in required if not os.getenv(k)]
    if missing:
        print(f"ERROR: Missing environment variables: {', '.join(missing)}")
        print("Copy .env.example to .env and fill in all values.")
        return

    channel_id = int(os.environ["TARGET_CHANNEL_ID"])
    nebius = get_nebius_client()

    agents = [
        (BuffettAgent(nebius, channel_id), os.environ["BUFFETT_TOKEN"], "Buffett"),
        (MungerAgent(nebius, channel_id),  os.environ["MUNGER_TOKEN"],  "Munger"),
        (SorosAgent(nebius, channel_id),   os.environ["SOROS_TOKEN"],   "Soros"),
        (DalioAgent(nebius, channel_id),   os.environ["DALIO_TOKEN"],   "Dalio"),
        (LynchAgent(nebius, channel_id),   os.environ["LYNCH_TOKEN"],   "Lynch"),
    ]

    print("Starting all 5 agents...")
    await asyncio.gather(
        *[run_agent(agent, token, name) for agent, token, name in agents]
    )


if __name__ == "__main__":
    asyncio.run(main())
