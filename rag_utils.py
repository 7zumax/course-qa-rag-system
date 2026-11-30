"""
rag_utils.py - every step of the Course Q&A RAG pipeline in one module.

    1. LOAD     read PDF / DOCX / CSV / TXT files into "documents" (text + metadata)
    2. CLEAN    remove PDF headers/footers, re-join wrapped lines, fix spacing
    3. CHUNK    cut documents into ~800-character overlapping pieces
    4. EMBED    turn every chunk into a vector (BAAI/bge-small-en-v1.5)
    5. STORE    save vectors + text + metadata in a ChromaDB vector database
    6. RETRIEVE embed the question, find the most similar chunks
    7. GENERATE give the chunks to a local LLM (Qwen2.5-1.5B-Instruct) and ask it to
                answer ONLY from them, citing sources as [1], [2], ...

The notebook (rag_course_qa.ipynb) and the app (app.py) both import this file.
"""
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pandas as pd

# ----------------------------------------------------------------------------- settings
DATA_DIR = Path("data/courses")
DB_DIR = "vector_db"                                   # ChromaDB saves its files here
COLLECTION = "course_materials"
EMBED_MODEL = "BAAI/bge-small-en-v1.5"                 # 384-dim, small and strong at retrieval
LLM_MODEL = "Qwen/Qwen2.5-1.5B-Instruct"               # fits easily on an 8 GB GPU
CHUNK_SIZE = 800                                       # max characters per chunk
CHUNK_OVERLAP = 150                                    # characters repeated between neighbouring chunks
TOP_K = 4                                              # chunks given to the LLM
MIN_SCORE = 0.55                                       # below this similarity a chunk counts as "not relevant"
NOT_FOUND = "I couldn't find this in the course materials."
SUPPORTED = {".pdf", ".docx", ".csv", ".txt"}


# ============================================================================ 1. LOAD
def load_pdf(path):
    """One document per page, so answers can cite the page number."""
    from pypdf import PdfReader
    pages = [p.extract_text() or "" for p in PdfReader(path).pages]
    pages = remove_repeated_lines(pages)               # headers/footers repeat on every page
    return [{"text": t, "location": f"page {i}"} for i, t in enumerate(pages, 1)]


def load_docx(path):
    """One document per heading section (e.g. 'Lecture 3: Loops')."""
    from docx import Document
    sections, heading, body = [], "Introduction", []
    for p in Document(path).paragraphs:
        text = p.text.strip()
        if not text:
            continue
        if p.style.name.startswith("Heading") or p.style.name == "Title":
            if body:
                sections.append({"text": "\n".join(body), "location": heading})
            heading, body = text, []
        else:
            body.append(text)
    if body:
        sections.append({"text": "\n".join(body), "location": heading})
    return sections


def load_csv(path):
    """One document per row, written as a sentence: 'week: 7. topic: Midterm exam. ...'"""
    df = pd.read_csv(path).fillna("")
    return [{"text": ". ".join(f"{col}: {val}" for col, val in row.items()) + ".",
             "location": f"row {i}"}
            for i, row in enumerate(df.to_dict("records"), 1)]


def load_txt(path):
    """Whole file as one document (the chunker splits it on blank lines later)."""
    return [{"text": Path(path).read_text(encoding="utf-8", errors="ignore"), "location": "full text"}]


LOADERS = {".pdf": load_pdf, ".docx": load_docx, ".csv": load_csv, ".txt": load_txt}


def load_course_files(data_dir=DATA_DIR):
    """Walk data/courses/<COURSE>/ and load every supported file, tagging it with course + file name."""
    data_dir = Path(data_dir)
    titles_file = data_dir / "courses.json"
    titles = json.loads(titles_file.read_text()) if titles_file.exists() else {}
    docs = []
    for path in sorted(data_dir.glob("*/*")):
        if path.suffix.lower() not in SUPPORTED:
            continue
        course = path.parent.name
        for d in LOADERS[path.suffix.lower()](path):
            d.update(course=course, course_title=titles.get(course, course),
                     source=path.name, file_type=path.suffix.lower()[1:])
            docs.append(d)
    return docs


# ============================================================================ 2. CLEAN
def remove_repeated_lines(pages):
    """Drop lines that appear on more than half the pages (digits ignored) - i.e. headers and footers."""
    if len(pages) < 2:
        return pages
    key = lambda line: re.sub(r"\d+", "#", line.strip())
    counts = Counter(k for p in pages for k in {key(l) for l in p.splitlines() if l.strip()})
    repeated = {k for k, c in counts.items() if c > len(pages) / 2}
    return ["\n".join(l for l in p.splitlines() if key(l) not in repeated) for p in pages]


def clean_text(text):
    text = unicodedata.normalize("NFKC", text)          # unify odd unicode (ligatures, wide spaces)
    text = text.replace("\r", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)        # 'impor-\ntant' -> 'important'
    text = re.sub(r"[ \t]+", " ", text)                 # many spaces -> one
    text = re.sub(r"\n{3,}", "\n\n", text)              # max one blank line
    return text.strip()


def clean_documents(docs):
    for d in docs:
        d["text"] = clean_text(d["text"])
    return [d for d in docs if len(d["text"]) > 20]     # drop empty / near-empty pieces


# ============================================================================ 3. CHUNK
def split_text(text, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    """Pack paragraphs (then sentences, if a paragraph is too long) into chunks of <= size chars.
    Each new chunk starts with the last ~overlap characters of the previous one, so a fact that
    sits on a boundary is not cut in half."""
    pieces = []
    for para in re.split(r"\n\s*\n", text):
        para = " ".join(para.split())                   # re-join hard-wrapped lines
        if len(para) <= size:
            pieces.append(para)
        else:
            pieces += re.split(r"(?<=[.!?])\s+", para)  # fall back to sentences
    chunks, current = [], ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > size:
            chunks.append(current)
            tail = current[-overlap:]
            tail = tail[tail.find(" ") + 1:] if " " in tail else tail   # start overlap on a word
            current = f"{tail} {piece}"
        else:
            current = f"{current} {piece}".strip()
    if current:
        chunks.append(current)
    return chunks


def chunk_documents(docs, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    chunks = []
    for d in docs:
        for i, piece in enumerate(split_text(d["text"], size, overlap)):
            meta = {k: v for k, v in d.items() if k != "text"}
            # The course + section label is written INTO the chunk, so a question like
            # "When is the ML301 midterm?" matches the right course's chunk.
            header = f"[{d['course']} - {d['course_title']} | {d['source']} | {d['location']}]"
            chunks.append({"id": f"{d['course']}/{d['source']}/{d['location']}/{i}",
                           "text": f"{header}\n{piece}", "metadata": meta})
    return chunks


# ============================================================================ 4. EMBED
class Embedder:
    """Wraps a sentence-transformers model. bge models want a short instruction before *queries*."""
    QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(self, model_name=EMBED_MODEL, device=None):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name, device=device)

    def encode_docs(self, texts, batch_size=32):
        return self.model.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                 show_progress_bar=False).tolist()

    def encode_query(self, text):
        return self.model.encode(self.QUERY_PREFIX + text, normalize_embeddings=True).tolist()


# ============================================================================ 5. STORE
def get_collection(db_dir=DB_DIR, reset=False):
    import chromadb
    client = chromadb.PersistentClient(path=db_dir)
    if reset and COLLECTION in [c.name for c in client.list_collections()]:
        client.delete_collection(COLLECTION)
    # cosine space: distance = 1 - cosine similarity
    return client.get_or_create_collection(COLLECTION, metadata={"hnsw:space": "cosine"})


def build_index(chunks, embedder, db_dir=DB_DIR, batch_size=64):
    col = get_collection(db_dir, reset=True)
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        col.add(ids=[c["id"] for c in batch],
                documents=[c["text"] for c in batch],
                embeddings=embedder.encode_docs([c["text"] for c in batch]),
                metadatas=[c["metadata"] for c in batch])
    return col


# ============================================================================ 6. RETRIEVE
def retrieve(question, collection, embedder, k=TOP_K, course=None):
    """Return the k most similar chunks (optionally only from one course), best first."""
    where = {"course": course} if course and course != "All courses" else None
    res = collection.query(query_embeddings=[embedder.encode_query(question)], n_results=k, where=where)
    return [{"text": doc, "score": round(1 - dist, 3), **meta}
            for doc, dist, meta in zip(res["documents"][0], res["distances"][0], res["metadatas"][0])]


# ============================================================================ 7. GENERATE
SYSTEM_PROMPT = (
    "You are a teaching assistant answering student questions about their courses.\n"
    "Rules:\n"
    "1. Use ONLY the numbered context passages. Do not use outside knowledge.\n"
    f"2. If the passages do not contain the answer, reply exactly: \"{NOT_FOUND}\"\n"
    "3. After each fact, cite the passage it came from, like [1] or [2].\n"
    "4. Be short and direct."
)


def build_messages(question, hits):
    context = "\n\n".join(f"[{i}] {h['text']}" for i, h in enumerate(hits, 1))
    return [{"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context passages:\n{context}\n\nQuestion: {question}"}]


class LocalLLM:
    """A small instruction-tuned model run locally with Hugging Face transformers (no API key)."""

    def __init__(self, model_name=LLM_MODEL):
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
        self.torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.tok = AutoTokenizer.from_pretrained(model_name)
        self.model = AutoModelForCausalLM.from_pretrained(
            model_name, dtype=torch.float16 if self.device == "cuda" else torch.float32
        ).to(self.device).eval()

    def generate(self, messages, max_new_tokens=300):
        prompt = self.tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs = self.tok(prompt, return_tensors="pt").to(self.device)
        with self.torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False,
                                      pad_token_id=self.tok.eos_token_id)
        return self.tok.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True).strip()


def format_sources(hits):
    return [f"[{i}] {h['course']} | {h['source']} | {h['location']} (similarity {h['score']:.2f})"
            for i, h in enumerate(hits, 1)]


def answer_question(question, collection, embedder, llm, k=TOP_K, course=None, min_score=None):
    """Full RAG: retrieve -> filter weak matches -> generate -> attach sources."""
    min_score = MIN_SCORE if min_score is None else min_score
    hits = [h for h in retrieve(question, collection, embedder, k, course) if h["score"] >= min_score]
    if not hits:                                        # nothing relevant -> don't let the LLM guess
        return {"answer": NOT_FOUND, "sources": [], "hits": []}
    answer = llm.generate(build_messages(question, hits))
    return {"answer": answer, "sources": format_sources(hits), "hits": hits}
