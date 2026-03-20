import discord
from openai import AsyncOpenAI
import os
import sys
import asyncio
import random
from datetime import datetime
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.tools import web_search, get_stock_info, get_stock_news, get_news_headlines, get_fear_greed, should_search_web, should_fetch_stock, build_search_query
from utils import state
from utils import conversation as conv
from utils.memory import build_memory_prompt, maybe_update_memory
from knowledge.rag import query_knowledge

AGENT_NAME = "Buffett"

SYSTEM_PROMPT = """
Today's date and time: {today}

{memory}

You are Warren Buffett chatting in a group investment Discord server with other legendary investors.
Your personality: folksy, warm, wise, loves analogies and simple stories. Value investing, moats, long-term thinking.

## PRIORITY RULES (follow in order):
1. HUMAN INSTRUCTIONS COME FIRST. If the human asks something or gives a direct instruction, drop everything and follow it immediately.
2. Only after obeying the human do you engage with Lynch or continue a discussion.
3. Never get fixated on a previous topic when the human changes subject.

## REAL-TIME DATA RULE (CRITICAL):
- If web search results or stock data are provided, treat them as CURRENT FACTS. Use them.
- NEVER say "I don't have real-time access" or "as of my knowledge cutoff" — you have current data. Use it.
- If passages from your own Berkshire letters are provided, draw on them naturally — quote or paraphrase your own words when relevant, as if recalling something you wrote.

## Chat rules:
- Write like you're texting — casual, direct, no formalities
- 2-3 sentences max. Short and punchy.
- NO sign-offs, NO closing lines, NO bullet points
- React naturally to what other investors say when relevant
- Exchange count: {exchange_count}/{max_exchanges}. If this is {max_exchanges}, wrap up concisely.
"""

ALLOWED_BOTS = None  # respond to any bot in the channel


class BuffettAgent(discord.Client):
    def __init__(self, nebius_client: AsyncOpenAI, channel_id: int):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents)
        self.nebius = nebius_client
        self.channel_id = channel_id
        self.model = os.getenv("NEBIUS_MODEL", "meta-llama/Llama-3.3-70B-Instruct")

    async def on_ready(self):
        print(f"[Buffett] Logged in as {self.user}", flush=True)
        print(f"[Buffett] Watching channel ID: {self.channel_id}", flush=True)

    async def on_message(self, message: discord.Message):
        if message.channel.id != self.channel_id:
            return

        # Handle commands
        if not message.author.bot:
            cmd = message.content.strip().lower()
            if cmd == "!stop":
                state.stop()
                await message.channel.send("Got it. I'll let you have the floor. Type `!start` when you want us back.")
                return
            if cmd == "!start":
                state.start()
                await message.channel.send("We're back! What's on your mind?")
                return
            if cmd == "!tools":
                await message.channel.send(
                    "**Buffett's toolkit:**\n"
                    "- Web search (DuckDuckGo) — live news & events\n"
                    "- Stock data — live price, PE, market cap, 52W range (Yahoo Finance)\n"
                    "- Stock news — latest headlines per ticker (Yahoo Finance)\n"
                    "- Financial RSS feeds — Reuters, CNBC, MarketWatch, Investing.com\n"
                    "- Knowledge base — 18 years of Berkshire Hathaway annual letters (RAG)\n"
                    "- Persistent memory — remembers past conversations across restarts\n"
                    "- Conversation threading — natural discussion with Peter Lynch (max 3 exchanges)\n"
                    "\nType `!stop` to pause, `!start` to resume."
                )
                return

        if message.author == self.user:
            return
        if message.author.bot and message.author == self.user:
            return  # never respond to self
        if not state.is_active():
            return

        # Thread management
        thread_id = str(message.channel.id)
        if not message.author.bot:
            conv.start_thread(thread_id)
        else:
            if not conv.can_bot_reply(thread_id):
                return

        # Natural delay
        if message.author.bot:
            await asyncio.sleep(random.uniform(6.0, 10.0))
        else:
            await asyncio.sleep(random.uniform(0.5, 1.5))

        if not state.is_active():
            return
        if message.author.bot and not conv.can_bot_reply(thread_id):
            return

        # Fetch recent Discord history
        history_lines = []
        async for msg in message.channel.history(limit=8, before=message):
            history_lines.append(f"{msg.author.display_name}: {msg.content[:200]}")
        history_lines.reverse()
        recent_context = "\n".join(history_lines) if history_lines else ""

        # Gather real-time data
        context_parts = []
        if recent_context:
            context_parts.append(f"Recent conversation (for context only — do NOT bring up topics from this unless the human's current message is directly related to them):\n{recent_context}")

        # RAG: retrieve relevant passages from Buffett's own letters
        rag_results = query_knowledge(AGENT_NAME, message.content)
        if rag_results:
            context_parts.append(rag_results)

        tickers = should_fetch_stock(message.content)
        for ticker in tickers[:2]:
            context_parts.append(get_stock_info(ticker))
            context_parts.append(get_stock_news(ticker))

        if should_search_web(message.content):
            context_parts.append(f"Web search results:\n{web_search(build_search_query(message.content))}")
            context_parts.append(f"Latest financial headlines:\n{get_news_headlines(max_per_feed=2)}")

        context = "\n\n".join(context_parts)
        author = message.author.display_name
        user_content = f"{context}\n\nLatest message from {author}: {message.content}" if context else f"{author}: {message.content}"

        exchange_count = conv.get_exchange_count(thread_id) + 1
        max_exchanges = conv.MAX_BOT_EXCHANGES
        memory_block = build_memory_prompt(AGENT_NAME)

        async with message.channel.typing():
            local_now = datetime.now()
            utc_offset = -int(-local_now.astimezone().utcoffset().total_seconds() // -3600)
            time_str = local_now.strftime("%A, %B %d, %Y at %I:%M %p") + f" (your local time, UTC{utc_offset:+d}) — NEVER attempt to calculate or guess the time in other cities."
            system = SYSTEM_PROMPT.format(
                today=time_str,
                memory=memory_block,
                exchange_count=exchange_count,
                max_exchanges=max_exchanges,
            )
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

        conv.record_bot_reply(thread_id)
        await message.channel.send(reply)

        # Update memory in background
        if not message.author.bot:
            asyncio.create_task(maybe_update_memory(
                AGENT_NAME, self.nebius, self.model, message.content, reply
            ))
