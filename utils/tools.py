"""
Shared financial tools available to all agents:
- web_search()          — DuckDuckGo web search
- get_news_headlines()  — Live RSS headlines from Reuters, CNBC, FT, Yahoo Finance
- get_stock_info()      — Live price, PE, market cap, 52w range via yfinance
- get_stock_news()      — Latest news for a specific ticker via yfinance
- get_fear_greed()      — CNN Fear & Greed index
- get_macro_data()      — Key macro indicators (10Y yield, DXY, Gold, Oil, BTC, S&P)
- should_search_web()   — Heuristic: should we search for this message?
- build_search_query()  — Append current year to query for fresher results
- should_fetch_stock()  — Extract ticker symbols from message
"""

import requests
import yfinance as yf
import feedparser
from datetime import datetime

try:
    from ddgs import DDGS
except ImportError:
    from duckduckgo_search import DDGS


# ---------------------------------------------------------------------------
# Web search
# ---------------------------------------------------------------------------

def web_search(query: str, max_results: int = 4) -> str:
    """Search the web via DuckDuckGo and return a summary string."""
    try:
        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        if not results:
            return "No web results found."
        lines = [f"- {r['title']}: {r['body']} ({r['href']})" for r in results]
        return "\n".join(lines)
    except Exception as e:
        return f"Web search error: {e}"


# ---------------------------------------------------------------------------
# Financial news RSS feeds
# ---------------------------------------------------------------------------

NEWS_FEEDS = {
    "Reuters Business": "https://feeds.reuters.com/reuters/businessNews",
    "CNBC Top News":    "https://feeds.nbcnews.com/nbcnews/public/business",
    "Yahoo Finance":    "https://finance.yahoo.com/news/rssindex",
    "Investing.com":    "https://www.investing.com/rss/news.rss",
    "MarketWatch":      "https://feeds.marketwatch.com/marketwatch/topstories",
}


def get_news_headlines(max_per_feed: int = 3) -> str:
    """Pull latest headlines from major financial RSS feeds."""
    all_headlines = []
    for source, url in NEWS_FEEDS.items():
        try:
            feed = feedparser.parse(url)
            entries = feed.entries[:max_per_feed]
            for e in entries:
                title = e.get("title", "").strip()
                summary = e.get("summary", "")[:150].strip()
                published = e.get("published", "")[:16]
                all_headlines.append(f"[{source}] {title} — {summary} ({published})")
        except Exception:
            continue
    if not all_headlines:
        return "No headlines available."
    return "\n".join(all_headlines)


# ---------------------------------------------------------------------------
# Stock data & news
# ---------------------------------------------------------------------------

def get_stock_info(ticker: str) -> str:
    """Get live stock data for a ticker symbol."""
    try:
        t = yf.Ticker(ticker.upper())
        info = t.info
        price = info.get("currentPrice") or info.get("regularMarketPrice", "N/A")
        prev_close = info.get("previousClose", "N/A")
        pe = info.get("trailingPE", "N/A")
        fwd_pe = info.get("forwardPE", "N/A")
        market_cap = info.get("marketCap", "N/A")
        week_52_low = info.get("fiftyTwoWeekLow", "N/A")
        week_52_high = info.get("fiftyTwoWeekHigh", "N/A")
        div_yield = info.get("dividendYield", "N/A")
        name = info.get("longName", ticker.upper())
        sector = info.get("sector", "N/A")

        if market_cap != "N/A":
            market_cap = f"${market_cap/1e9:.1f}B"
        if div_yield != "N/A":
            div_yield = f"{div_yield*100:.2f}%"

        return (
            f"{name} ({ticker.upper()}) | Sector: {sector}\n"
            f"Price: ${price} | Prev Close: ${prev_close}\n"
            f"Market Cap: {market_cap} | Trailing PE: {pe} | Forward PE: {fwd_pe}\n"
            f"52W Range: ${week_52_low} - ${week_52_high} | Div Yield: {div_yield}"
        )
    except Exception as e:
        return f"Stock data error for {ticker}: {e}"


def get_stock_news(ticker: str, max_items: int = 4) -> str:
    """Get latest news headlines for a specific ticker from Yahoo Finance."""
    try:
        t = yf.Ticker(ticker.upper())
        news = t.news
        if not news:
            return f"No recent news found for {ticker.upper()}."
        lines = [f"--- Latest news for {ticker.upper()} ---"]
        for item in news[:max_items]:
            title = item.get("title", "")
            publisher = item.get("publisher", "")
            ts = item.get("providerPublishTime", 0)
            date = datetime.fromtimestamp(ts).strftime("%b %d %Y") if ts else ""
            lines.append(f"- [{publisher}] {title} ({date})")
        return "\n".join(lines)
    except Exception as e:
        return f"Stock news error for {ticker}: {e}"


# ---------------------------------------------------------------------------
# Macro & sentiment
# ---------------------------------------------------------------------------

def get_fear_greed() -> str:
    """Get the CNN Fear & Greed Index."""
    try:
        url = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=5)
        data = r.json()
        score = data["fear_and_greed"]["score"]
        rating = data["fear_and_greed"]["rating"]
        prev = data["fear_and_greed"]["previous_close"]
        return f"CNN Fear & Greed Index: {score:.0f}/100 ({rating.upper()}) | Previous close: {prev:.0f}"
    except Exception as e:
        return f"Fear & Greed data unavailable: {e}"


def get_macro_data() -> str:
    """Get key macro indicators: 10Y yield, DXY, Gold, Oil, BTC, S&P."""
    symbols = {
        "10Y Treasury Yield": "^TNX",
        "US Dollar Index":    "DX-Y.NYB",
        "Gold":               "GC=F",
        "Crude Oil (WTI)":    "CL=F",
        "Bitcoin (BTC)":      "BTC-USD",
        "S&P 500":            "^GSPC",
        "NASDAQ":             "^IXIC",
        "VIX (Volatility)":   "^VIX",
    }
    lines = [f"--- Key Macro Data ({datetime.now().strftime('%b %d %Y %H:%M')}) ---"]
    for name, sym in symbols.items():
        try:
            t = yf.Ticker(sym)
            price = t.fast_info.last_price
            lines.append(f"{name}: {price:.2f}")
        except Exception:
            lines.append(f"{name}: N/A")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def should_search_web(message: str) -> bool:
    """Always search — every financial question benefits from fresh context."""
    skip = ["!stop", "!start", "hello", "hi ", "hey ", "thanks", "thank you", "lol", "haha"]
    msg_lower = message.lower().strip()
    return not any(msg_lower.startswith(s) or msg_lower == s for s in skip)


def build_search_query(message: str) -> str:
    """Build a better search query by appending the current year."""
    year = datetime.now().year
    if str(year) in message or str(year - 1) in message:
        return message
    return f"{message} {year}"


def should_fetch_stock(message: str) -> list[str]:
    """Extract ticker symbols from the message (e.g. $AAPL or AAPL)."""
    import re
    tickers = re.findall(r'\$([A-Z]{1,5})|\b([A-Z]{1,5})\b', message)
    exclude = {
        "I", "A", "FOR", "THE", "AND", "OR", "IN", "ON", "AT", "TO", "OF",
        "IS", "IT", "BE", "DO", "AI", "US", "UK", "EU", "BUY", "SELL",
        "WHAT", "HOW", "WHY", "WHO", "CAN", "YOU", "ME", "MY", "IF", "SO",
        "NO", "GO", "UP", "DOWN", "GET", "GOT", "HIS", "HER", "WE", "HE",
    }
    found = []
    for t1, t2 in tickers:
        t = t1 or t2
        if t and t not in exclude and len(t) >= 2:
            found.append(t)
    return list(dict.fromkeys(found))
