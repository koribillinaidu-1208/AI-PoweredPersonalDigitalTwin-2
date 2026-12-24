"""In-memory vector store: starts empty on every run, nothing is saved to disk."""
from pathlib import Path
from hashlib import sha1
import chromadb
from pypdf import PdfReader
from chromadb.config import Settings

DATA = Path(__file__).parent / "data"
client = chromadb.EphemeralClient(settings=Settings(anonymized_telemetry=False))
col = client.get_or_create_collection("twin")
latest = None  # the file uploaded most recently in this run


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


def add(text, source):
    """Index one file's chunks, tagged with the file name and position."""
    parts = list(chunks(text))
    if parts:
        col.upsert(ids=[sha1(f"{source}:{i}".encode()).hexdigest() for i in range(len(parts))],
                   documents=parts,
                   metadatas=[{"source": source, "pos": i} for i in range(len(parts))])
    return len(parts)


def search(query, k=4):
    """Chunks from the latest uploaded file, plus any typed notes."""
    found = []
    for source in (latest, "notes"):
        if not source:
            continue
        all_parts = col.get(where={"source": source})
        ordered = [d for _, d in sorted(zip((m["pos"] for m in all_parts["metadatas"]),
                                            all_parts["documents"]))]
        if len(ordered) <= 12:  # small file: give the model everything
            found += ordered
        else:  # always keep the first chunk, where names and titles usually are
            best = col.query(query_texts=[query], n_results=k,
                             where={"source": source})["documents"][0]
            found += [ordered[0]] + [d for d in best if d != ordered[0]]
    return found


notes = []  # text typed into "teach" during this run


def remember(text, filename=None):
    global latest
    if filename:
        if latest:  # drop the previous file
            col.delete(where={"source": latest})
        latest = "file:" + filename
        col.delete(where={"source": latest})
        return add(text, latest)
    notes.append(text)
    add("\n\n".join(notes), "notes")
    return len(list(chunks(text)))