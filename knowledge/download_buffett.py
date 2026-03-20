"""
Downloads Warren Buffett's Berkshire Hathaway shareholder letters (1977-2023)
and other key materials, then builds a ChromaDB vector knowledge base.

Usage:
    python knowledge/download_buffett.py
"""

import os
import sys
import requests
import re
from pathlib import Path

# ---------------------------------------------------------------------------
# Buffett materials to download
# ---------------------------------------------------------------------------

# Berkshire annual letters are publicly available on berkshirehathaway.com
LETTER_URLS = {
    # Format: year -> URL
    **{str(y): f"https://www.berkshirehathaway.com/letters/{y}ltr.pdf" for y in range(1995, 2024)},
    # Pre-1995 letters are in a different format
    "1977-1994": "https://www.berkshirehathaway.com/letters/letters.html",
}

# Additional text sources
TEXT_SOURCES = {
    "buffett_essays_fortune.txt": (
        "https://raw.githubusercontent.com/ranahaani/GNews/main/README.md"  # placeholder
    ),
}

RAW_DIR = Path(__file__).parent / "buffett" / "raw"
PROCESSED_DIR = Path(__file__).parent / "buffett" / "processed"


def download_pdf(url: str, dest: Path) -> bool:
    if dest.exists():
        print(f"  Already downloaded: {dest.name}")
        return True
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=30)
        if r.status_code == 200 and b"%PDF" in r.content[:10]:
            dest.write_bytes(r.content)
            print(f"  Downloaded: {dest.name} ({len(r.content)//1024}KB)")
            return True
        else:
            print(f"  Skipped (not a PDF or 404): {url}")
            return False
    except Exception as e:
        print(f"  Error downloading {url}: {e}")
        return False


def extract_text_from_pdf(pdf_path: Path) -> str:
    try:
        import PyPDF2
        text = []
        with open(pdf_path, "rb") as f:
            reader = PyPDF2.PdfReader(f)
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    text.append(t)
        return "\n".join(text)
    except Exception as e:
        print(f"  Error extracting {pdf_path.name}: {e}")
        return ""


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> list[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    i = 0
    while i < len(words):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap
    return [c for c in chunks if len(c.strip()) > 100]


def build_knowledge_base():
    import chromadb
    from chromadb.utils import embedding_functions

    print("\nBuilding Buffett knowledge base...")
    db_path = Path(__file__).parent / "buffett" / "vectordb"
    db_path.mkdir(parents=True, exist_ok=True)

    client = chromadb.PersistentClient(path=str(db_path))
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    # Delete existing collection to rebuild fresh
    try:
        client.delete_collection("buffett")
    except Exception:
        pass

    collection = client.create_collection("buffett", embedding_function=ef)

    all_chunks = []
    all_ids = []
    all_metas = []

    # Process all text files in processed dir
    for txt_file in sorted(PROCESSED_DIR.glob("*.txt")):
        print(f"  Indexing: {txt_file.name}")
        text = txt_file.read_text(encoding="utf-8", errors="ignore")
        chunks = chunk_text(text)
        for i, chunk in enumerate(chunks):
            all_chunks.append(chunk)
            all_ids.append(f"{txt_file.stem}_{i}")
            all_metas.append({"source": txt_file.name, "chunk": i})

    if not all_chunks:
        print("No text files found to index. Run download step first.")
        return

    # Add in batches
    batch_size = 100
    for i in range(0, len(all_chunks), batch_size):
        collection.add(
            documents=all_chunks[i:i+batch_size],
            ids=all_ids[i:i+batch_size],
            metadatas=all_metas[i:i+batch_size],
        )
    print(f"  Indexed {len(all_chunks)} chunks into vector DB.")


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    print("Step 1: Downloading Berkshire annual letters (PDFs)...")
    downloaded = []
    for year, url in LETTER_URLS.items():
        if "html" in url:
            continue  # skip HTML format for now
        dest = RAW_DIR / f"berkshire_letter_{year}.pdf"
        if download_pdf(url, dest):
            downloaded.append(dest)

    print(f"\nStep 2: Extracting text from {len(downloaded)} PDFs...")
    for pdf_path in downloaded:
        txt_path = PROCESSED_DIR / (pdf_path.stem + ".txt")
        if txt_path.exists():
            print(f"  Already extracted: {txt_path.name}")
            continue
        text = extract_text_from_pdf(pdf_path)
        if text:
            txt_path.write_text(text, encoding="utf-8")
            print(f"  Extracted: {txt_path.name} ({len(text)} chars)")

    print("\nStep 3: Building vector knowledge base...")
    build_knowledge_base()
    print("\nDone! Knowledge base ready at knowledge/buffett/vectordb/")


if __name__ == "__main__":
    main()
