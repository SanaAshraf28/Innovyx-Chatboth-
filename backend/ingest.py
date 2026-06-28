import os
import json
import glob
from pathlib import Path

import fitz  # PyMuPDF
from openai import OpenAI
from pinecone import Pinecone

BASE_DIR = Path(__file__).parent
FILES_DIR = BASE_DIR.parent / "Files"
INGESTED_RECORD = BASE_DIR / ".ingested.json"
NAMESPACE = "try2"
CHUNK_SIZE = 3000
OVERLAP = 400
EMBED_MODEL = "text-embedding-3-small"
BATCH_SIZE = 100


def _load_record() -> dict:
    if INGESTED_RECORD.exists():
        return json.loads(INGESTED_RECORD.read_text())
    return {}


def _save_record(record: dict):
    INGESTED_RECORD.write_text(json.dumps(record, indent=2))


def _extract_pages(pdf_path: str) -> list[dict]:
    doc = fitz.open(pdf_path)
    pages = []
    for i, page in enumerate(doc):
        text = page.get_text().strip()
        if text:
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


def _chunk_pages(pages: list[dict]) -> list[dict]:
    """Flatten all pages into one text stream, chunk with overlap, track page numbers."""
    # Build a map of character positions to page numbers
    full_text = ""
    char_to_page = []
    for p in pages:
        start = len(full_text)
        full_text += p["text"] + "\n\n"
        char_to_page.extend([p["page"]] * (len(full_text) - start))

    chunks = []
    pos = 0
    while pos < len(full_text):
        end = min(pos + CHUNK_SIZE, len(full_text))
        chunk_text = full_text[pos:end].strip()
        if chunk_text:
            page_num = char_to_page[pos] if pos < len(char_to_page) else pages[-1]["page"]
            chunks.append({"text": chunk_text, "page": page_num})
        pos += CHUNK_SIZE - OVERLAP

    return chunks


EMBED_DIMENSIONS = 512


def _embed_chunks(client: OpenAI, texts: list[str]) -> list[list[float]]:
    resp = client.embeddings.create(model=EMBED_MODEL, input=texts, dimensions=EMBED_DIMENSIONS)
    return [item.embedding for item in resp.data]


def _ingest_pdf(pdf_path: str, client: OpenAI, index) -> int:
    filename = os.path.basename(pdf_path)
    print(f"[ingest] Extracting text from {filename}...")
    pages = _extract_pages(pdf_path)
    print(f"[ingest] Found {len(pages)} pages with text.")

    chunks = _chunk_pages(pages)
    print(f"[ingest] Created {len(chunks)} chunks.")

    texts = [c["text"] for c in chunks]
    print(f"[ingest] Embedding {len(texts)} chunks...")
    embeddings = _embed_chunks(client, texts)

    vectors = []
    for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
        vectors.append({
            "id": f"{filename}-{i}",
            "values": emb,
            "metadata": {
                "text": chunk["text"],
                "source": filename,
                "page": chunk["page"],
            },
        })

    print(f"[ingest] Upserting {len(vectors)} vectors to Pinecone namespace '{NAMESPACE}'...")
    for i in range(0, len(vectors), BATCH_SIZE):
        index.upsert(vectors=vectors[i : i + BATCH_SIZE], namespace=NAMESPACE)

    print(f"[ingest] Done: {filename} ({len(vectors)} vectors)")
    return len(vectors)


def run():
    """Called on startup. Ingests any PDFs in Files/ not yet ingested."""
    record = _load_record()

    pdf_paths = glob.glob(str(FILES_DIR / "*.pdf"))
    if not pdf_paths:
        print("[ingest] No PDFs found in Files/")
        return

    new_files = [p for p in pdf_paths if os.path.basename(p) not in record]
    if not new_files:
        print(f"[ingest] All {len(pdf_paths)} PDF(s) already ingested. Skipping.")
        return

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    pc = Pinecone(api_key=os.environ["PINECONE_API_KEY"])
    index = pc.Index(os.environ["PINECONE_INDEX"])

    for pdf_path in new_files:
        filename = os.path.basename(pdf_path)
        try:
            count = _ingest_pdf(pdf_path, client, index)
            record[filename] = {"chunks": count}
            _save_record(record)
        except Exception as e:
            print(f"[ingest] ERROR ingesting {filename}: {e}")
            raise
