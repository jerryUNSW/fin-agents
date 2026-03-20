"""
Scrapes and compiles additional Warren Buffett knowledge:
- Interview transcripts (CNBC, Charlie Rose, etc.)
- Famous speeches (University talks, etc.)
- Quotes and wisdom compilations
- Wikipedia biography

Runs after download_buffett.py — adds more text to processed/ dir
then rebuilds the vector DB with all sources combined.
"""

import requests
from pathlib import Path
from datetime import datetime

RAW_DIR = Path(__file__).parent / "buffett" / "raw"
PROCESSED_DIR = Path(__file__).parent / "buffett" / "processed"

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; research-bot/1.0)"}

# ---------------------------------------------------------------------------
# Publicly available text sources
# ---------------------------------------------------------------------------

SOURCES = [
    {
        "name": "buffett_wikipedia",
        "url": "https://en.wikipedia.org/w/api.php?action=query&titles=Warren_Buffett&prop=extracts&explaintext=1&format=json",
        "type": "wikipedia",
    },
    {
        "name": "buffett_quotes_wikiquote",
        "url": "https://en.wikiquote.org/w/api.php?action=query&titles=Warren_Buffett&prop=extracts&explaintext=1&format=json",
        "type": "wikipedia",
    },
    {
        "name": "buffett_essay_superinvestors",
        "url": "https://www8.gsb.columbia.edu/sites/valueinvesting/files/files/Buffett1984.pdf",
        "type": "pdf",
    },
    {
        "name": "buffett_essay_owner_manual",
        "url": "https://www.berkshirehathaway.com/ownman.pdf",
        "type": "pdf",
    },
    {
        "name": "buffett_1977_letter",
        "url": "https://www.berkshirehathaway.com/letters/1977.html",
        "type": "html",
    },
    {
        "name": "buffett_1978_letter",
        "url": "https://www.berkshirehathaway.com/letters/1978.html",
        "type": "html",
    },
    {
        "name": "buffett_1979_letter",
        "url": "https://www.berkshirehathaway.com/letters/1979.html",
        "type": "html",
    },
    {
        "name": "buffett_1980_letter",
        "url": "https://www.berkshirehathaway.com/letters/1980.html",
        "type": "html",
    },
    {
        "name": "buffett_1981_letter",
        "url": "https://www.berkshirehathaway.com/letters/1981.html",
        "type": "html",
    },
    {
        "name": "buffett_1982_letter",
        "url": "https://www.berkshirehathaway.com/letters/1982.html",
        "type": "html",
    },
    {
        "name": "buffett_1983_letter",
        "url": "https://www.berkshirehathaway.com/letters/1983.html",
        "type": "html",
    },
    {
        "name": "buffett_1984_letter",
        "url": "https://www.berkshirehathaway.com/letters/1984.html",
        "type": "html",
    },
    {
        "name": "buffett_1985_letter",
        "url": "https://www.berkshirehathaway.com/letters/1985.html",
        "type": "html",
    },
    {
        "name": "buffett_1986_letter",
        "url": "https://www.berkshirehathaway.com/letters/1986.html",
        "type": "html",
    },
    {
        "name": "buffett_1987_letter",
        "url": "https://www.berkshirehathaway.com/letters/1987.html",
        "type": "html",
    },
    {
        "name": "buffett_1988_letter",
        "url": "https://www.berkshirehathaway.com/letters/1988.html",
        "type": "html",
    },
    {
        "name": "buffett_1989_letter",
        "url": "https://www.berkshirehathaway.com/letters/1989.html",
        "type": "html",
    },
    {
        "name": "buffett_1990_letter",
        "url": "https://www.berkshirehathaway.com/letters/1990.html",
        "type": "html",
    },
    {
        "name": "buffett_1991_letter",
        "url": "https://www.berkshirehathaway.com/letters/1991.html",
        "type": "html",
    },
    {
        "name": "buffett_1992_letter",
        "url": "https://www.berkshirehathaway.com/letters/1992.html",
        "type": "html",
    },
    {
        "name": "buffett_1993_letter",
        "url": "https://www.berkshirehathaway.com/letters/1993.html",
        "type": "html",
    },
    {
        "name": "buffett_1994_letter",
        "url": "https://www.berkshirehathaway.com/letters/1994.html",
        "type": "html",
    },
]


def fetch_wikipedia(url: str) -> str:
    try:
        r = requests.get(url, headers=HEADERS, timeout=15)
        data = r.json()
        pages = data.get("query", {}).get("pages", {})
        for page in pages.values():
            return page.get("extract", "")
    except Exception as e:
        print(f"  Wikipedia fetch error: {e}")
    return ""


def fetch_html(url: str) -> str:
    try:
        from bs4 import BeautifulSoup
        r = requests.get(url, headers=HEADERS, timeout=15)
        soup = BeautifulSoup(r.text, "html.parser")
        # Remove scripts/styles
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator="\n", strip=True)
    except Exception as e:
        print(f"  HTML fetch error: {e}")
    return ""


def fetch_pdf(url: str, dest: Path) -> str:
    try:
        import PyPDF2
        if not dest.exists():
            r = requests.get(url, headers=HEADERS, timeout=30)
            if r.status_code == 200 and b"%PDF" in r.content[:10]:
                dest.write_bytes(r.content)
            else:
                print(f"  Not a PDF or 404: {url}")
                return ""
        with open(dest, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            return "\n".join(p.extract_text() or "" for p in reader.pages)
    except Exception as e:
        print(f"  PDF fetch error: {e}")
    return ""


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return [c for c in chunks if len(c.strip()) > 100]


def rebuild_knowledge_base():
    import chromadb
    from chromadb.utils import embedding_functions

    print("\nRebuilding vector knowledge base with all sources...")
    db_path = Path(__file__).parent / "buffett" / "vectordb"
    db_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(db_path))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")

    try:
        client.delete_collection("buffett")
    except Exception:
        pass
    collection = client.create_collection("buffett", embedding_function=ef)

    all_chunks, all_ids, all_metas = [], [], []
    for txt_file in sorted(PROCESSED_DIR.glob("*.txt")):
        print(f"  Indexing: {txt_file.name}")
        text = txt_file.read_text(encoding="utf-8", errors="ignore")
        for i, chunk in enumerate(chunk_text(text)):
            all_chunks.append(chunk)
            all_ids.append(f"{txt_file.stem}_{i}")
            all_metas.append({"source": txt_file.name, "chunk": i})

    if not all_chunks:
        print("No text to index.")
        return

    for i in range(0, len(all_chunks), 100):
        collection.add(
            documents=all_chunks[i:i+100],
            ids=all_ids[i:i+100],
            metadatas=all_metas[i:i+100],
        )
    print(f"  Total indexed: {len(all_chunks)} chunks from {len(list(PROCESSED_DIR.glob('*.txt')))} sources.")


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for source in SOURCES:
        name = source["name"]
        txt_path = PROCESSED_DIR / f"{name}.txt"

        if txt_path.exists():
            print(f"Already processed: {name}")
            continue

        print(f"Fetching: {name} ({source['type']})...")
        text = ""

        if source["type"] == "wikipedia":
            text = fetch_wikipedia(source["url"])
        elif source["type"] == "html":
            text = fetch_html(source["url"])
        elif source["type"] == "pdf":
            pdf_dest = RAW_DIR / f"{name}.pdf"
            text = fetch_pdf(source["url"], pdf_dest)

        if text and len(text) > 200:
            txt_path.write_text(text, encoding="utf-8")
            print(f"  Saved: {txt_path.name} ({len(text)} chars)")
        else:
            print(f"  No content retrieved for {name}")

    rebuild_knowledge_base()
    print("\nDone!")


if __name__ == "__main__":
    main()
