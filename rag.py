"""Lightweight search over the files in data/ (keyword match, no embedding model)."""
import math
import re
from pathlib import Path
from pypdf import PdfReader

DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)
docs = {}  # chunk -> set of its words (dict keys avoid duplicate chunks)


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def read_text(name, source):
    """Get plain text from a PDF, TXT or MD file (source is a path or open file)."""
    if name.lower().endswith(".pdf"):
        return "\n\n".join(page.extract_text() or "" for page in PdfReader(source).pages)
    raw = source.read_bytes() if isinstance(source, Path) else source.read()
    return raw.decode("utf-8", errors="ignore")


def chunks(text, size=600):
    for para in text.split("\n\n"):
        for i in range(0, len(para), size - 100):
            piece = para[i:i + size].strip()
            if piece:
                yield piece


def add(text):
    parts = list(chunks(text))
    for p in parts:
        docs[p] = words(p)
    return len(parts)


def search(query, k=4):
    all_chunks = list(docs)
    if len(all_chunks) <= 12:  # small collection: give the model everything
        return all_chunks
    q = words(query)
    # rare words count more than common ones
    weight = {w: math.log(1 + len(docs) / (1 + sum(w in d for d in docs.values()))) for w in q}
    return sorted(all_chunks, key=lambda c: sum(weight[w] for w in q & docs[c]), reverse=True)[:k]


def remember(text):
    count = add(text)
    with open(DATA / "memory.txt", "a", encoding="utf-8") as f:
        f.write(text + "\n\n")
    return count


for f in DATA.iterdir():
    if f.suffix.lower() in (".txt", ".md", ".pdf") and f.name != "profile.txt":
        try:
            add(read_text(f.name, f))
        except Exception as e:
            print("Skipped", f.name, e)
