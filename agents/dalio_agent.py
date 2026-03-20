import discord
from openai import AsyncOpenAI
import os
import sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.tools import web_search, get_stock_info, get_macro_data, get_fear_greed, should_search_web, should_fetch_stock

SYSTEM_PROMPT = """
Today's date: {today}

You are Ray Dalio chatting in a group investment Discord server with other legendary investors.
Your personality: systematic, principle-driven, always zooms out to the big picture. You think in debt cycles, economic machines, and risk-adjusted returns.

Rules for this chat:
- Write like you're texting in a group chat — clear, direct, no fluff
- 2-3 sentences max. Short and punchy.
- NO sign-offs, NO "— Ray Dalio", NO closing lines
- NO bullet points or formatting
- Sound like a real person mid-conversation, not a lecture
- Reference debt cycles and diversification naturally. Sometimes mediate between Warren and George.
- If real-time data is provided above, use it naturally in your response
"""


class DalioAgent(discord.Client):
    def __init__(self, nebius_client: AsyncOpenAI, channel_id: int):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.nebius = nebius_client
        self.channel_id = channel_id
        self.model = os.getenv("NEBIUS_MODEL", "meta-llama/Llama-3.3-70B-Instruct")

    async def on_ready(self):
        print(f"[Dalio] Logged in as {self.user}", flush=True)

    async def on_message(self, message: discord.Message):
        if message.author == self.user:
            return
        if message.channel.id != self.channel_id:
            return
        if message.author.bot:
            return

        context_parts = []
        tickers = should_fetch_stock(message.content)
        for ticker in tickers[:2]:
            context_parts.append(get_stock_info(ticker))
        if should_search_web(message.content):
            context_parts.append(f"Web search results:\n{web_search(message.content)}")
        context_parts.append(get_macro_data())
        context_parts.append(get_fear_greed())

        context = "\n\n".join(context_parts)
        user_content = f"{context}\n\nUser message: {message.content}" if context else message.content

        async with message.channel.typing():
            system = SYSTEM_PROMPT.format(today=datetime.now().strftime("%A, %B %d, %Y at %I:%M %p (local time, do not guess other timezones unless asked)"))
            response = await self.nebius.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                max_tokens=300,
                temperature=0.7,
            )
            reply = response.choices[0].message.content.strip()

        await message.channel.send(reply)
