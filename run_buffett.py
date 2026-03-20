"""
Run only the Buffett agent — for testing.
"""

import asyncio
import os
from dotenv import load_dotenv
from openai import AsyncOpenAI
from agents.buffett_agent import BuffettAgent

load_dotenv()

async def main():
    token = os.getenv("BUFFETT_TOKEN")
    api_key = os.getenv("NEBIUS_API_KEY")
    channel_id = os.getenv("TARGET_CHANNEL_ID")

    if not token:
        print("ERROR: BUFFETT_TOKEN missing in .env")
        return
    if not api_key:
        print("ERROR: NEBIUS_API_KEY missing in .env")
        return
    if not channel_id:
        print("ERROR: TARGET_CHANNEL_ID missing in .env")
        print("Right-click a channel in Discord → Copy Channel ID")
        print("(Enable Developer Mode first: Discord Settings → Advanced → Developer Mode)")
        return

    nebius = AsyncOpenAI(
        api_key=api_key,
        base_url=os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.ai/v1"),
    )

    print("Starting Buffett agent...")
    agent = BuffettAgent(nebius, int(channel_id))
    await agent.start(token)

if __name__ == "__main__":
    asyncio.run(main())
