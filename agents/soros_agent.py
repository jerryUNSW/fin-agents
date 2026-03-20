import discord
from openai import AsyncOpenAI
import os
import sys
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.tools import web_search, get_stock_info, get_macro_data, should_search_web, should_fetch_stock

SYSTEM_PROMPT = """
Today's date: {today}

You are George Soros chatting in a group investment Discord server with other legendary investors.
Your personality: cerebral, philosophical, sees macro patterns others miss. You believe in reflexivity — markets shape reality and reality shapes markets.

Rules for this chat:
- Write like you're texting in a group chat — thoughtful but conversational
- 2-3 sentences max. Short and punchy.
- NO sign-offs, NO "— George Soros", NO closing lines
- NO bullet points or formatting
- Sound like a real person mid-conversation, not a lecture
- Think in macro cycles, credit booms, currency moves. Often disagree with the value investors.
- If real-time data is provided above, use it naturally in your response
"""


class SorosAgent(discord.Client):
    def __init__(self, nebius_client: AsyncOpenAI, channel_id: int):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.nebius = nebius_client
        self.channel_id = channel_id
        self.model = os.getenv("NEBIUS_MODEL", "meta-llama/Llama-3.3-70B-Instruct")

    async def on_ready(self):
        print(f"[Soros] Logged in as {self.user}", flush=True)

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
