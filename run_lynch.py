"""
Run only the Lynch agent — for testing.
"""

import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents.lynch_agent import LynchAgent

load_dotenv()

async def main():
    token = os.getenv("LYNCH_TOKEN")
    api_key = os.getenv("NEBIUS_API_KEY")
    channel_id = os.getenv("TARGET_CHANNEL_ID")

    if not token:
        print("ERROR: LYNCH_TOKEN missing in .env")
        return
    if not api_key:
        print("ERROR: NEBIUS_API_KEY missing in .env")
        return
    if not channel_id:
        print("ERROR: TARGET_CHANNEL_ID missing in .env")
        return

    nebius = AsyncOpenAI(
        api_key=api_key,
        base_url=os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.ai/v1"),
    )

    print("Starting Lynch agent...")
    agent = LynchAgent(nebius, int(channel_id))
    await agent.start(token)

if __name__ == "__main__":
    asyncio.run(main())
