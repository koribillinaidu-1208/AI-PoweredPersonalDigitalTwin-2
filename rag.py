"""In-memory keyword search: starts empty on every run, nothing is saved to disk."""
import math
import re
from pathlib import Path
from pypdf import PdfReader

DATA = Path(__file__).parent / "data"
latest = []  # chunks of the file uploaded most recently in this run
notes = []   # text typed into "teach" during this run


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


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def best(parts, query, k):
    """A small file goes whole; otherwise the first chunk plus the closest matches."""
    if len(parts) <= 12:
        return parts
    sets = [words(p) for p in parts]
    # rare words count more than common ones
    weight = {w: math.log(1 + len(parts) / (1 + sum(w in s for s in sets))) for w in words(query)}
    order = sorted(range(len(parts)), key=lambda i: sum(weight[w] for w in weight if w in sets[i]),
                   reverse=True)[:k]
    return [parts[0]] + [parts[i] for i in order if i != 0]


def search(query, k=4):
    return best(latest, query, k) + best(notes, query, k)


def remember(text, filename=None):
    global latest
    parts = list(chunks(text))
    if filename:
        latest = parts  # replaces the previous file
    else:
        notes.extend(parts)
    return len(parts)
