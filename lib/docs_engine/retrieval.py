import os
import re
import pickle
import hashlib
import logging
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from groq import Groq

from embeddings import get_embeddings, build_faiss_index
from document_parser import download_and_parse

load_dotenv()

# ─── Groq Client ─────────────────────────────────────────────────────────────
_groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))
GROQ_MODEL = "llama-3.3-70b-versatile"

# ─── Cache ───────────────────────────────────────────────────────────────────
CACHE_DIR = "doc_cache"
os.makedirs(CACHE_DIR, exist_ok=True)

# In-memory cache: doc_url -> { pages, index }
_memory_cache: dict = {}

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# ─── Prompt Template ─────────────────────────────────────────────────────────
PROMPT_TEMPLATE = """You are an expert document analyst. Your task is to answer questions 
accurately based ONLY on the provided document clauses below.

CRITICAL INSTRUCTIONS:
1. Use ONLY the information from the clauses provided — never use external knowledge
2. Be specific about numbers, dates, percentages, and conditions mentioned
3. If multiple conditions apply, list them clearly
4. Use the exact terminology from the document when possible
5. If the clauses do not contain enough information to answer, respond with:
   "This information is not covered in the provided clauses."

ANSWER GUIDELINES:
- Match answer length to question complexity (brief for simple questions, detailed for multi-part ones)
- When relevant, always mention: limits, exclusions, conditions, effective dates, and eligibility criteria
- Cite specific clause numbers or section titles if available
- Answer in the same language as the question

Document Excerpts:
{context}

Question: {question}

Answer concisely and directly:"""


# ─── Cache helpers ────────────────────────────────────────────────────────────
def _cache_key(doc_url: str) -> str:
    return hashlib.md5(doc_url.encode()).hexdigest()


def _load_disk_cache(key: str):
    path = os.path.join(CACHE_DIR, f"{key}.pkl")
    if not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            data = pickle.load(f)
        # Rebuild FAISS from saved embeddings
        data["index"] = build_faiss_index(data["embeddings"])
        return data
    except Exception as e:
        logger.warning(f"Cache load failed: {e}")
        return None


def _save_disk_cache(key: str, pages: list[str], embeddings: np.ndarray):
    path = os.path.join(CACHE_DIR, f"{key}.pkl")
    try:
        with open(path, "wb") as f:
            pickle.dump({"pages": pages, "embeddings": embeddings}, f)
    except Exception as e:
        logger.warning(f"Cache save failed: {e}")


# ─── Single question processor ────────────────────────────────────────────────
def _answer_question(question: str, pages: list[str], index) -> str:
    """Retrieve top-k chunks for a question and ask Groq to answer."""
    try:
        q_emb = get_embeddings((question,))
        if q_emb is None:
            return "Unable to process this query."

        k = min(10, len(pages))
        _, indices = index.search(np.array([q_emb[0]], dtype=np.float32), k=k)
        chunks = [pages[i] for i in indices[0] if i < len(pages)]
        context = "\n\n---\n\n".join(chunks)

        prompt = PROMPT_TEMPLATE.format(context=context, question=question)

        response = _groq_client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=512,
        )
        answer = response.choices[0].message.content.strip()
        return _clean(answer)

    except Exception as e:
        logger.error(f"Error answering question '{question}': {e}")
        return "Unable to process this query."


def _clean(text: str) -> str:
    """Strip markdown artifacts from Groq output."""
    text = re.sub(r"^\s*#+\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    return text.strip()


# ─── Main entry ───────────────────────────────────────────────────────────────
def process_and_answer(doc_url: str, questions: list[str]) -> list[str]:
    """
    Full RAG pipeline:
    1. Parse document (cached)
    2. Embed chunks (cached)
    3. Answer all questions in parallel using Groq
    """
    # Check if this is a cached local file
    if doc_url.startswith("file://"):
        filename = doc_url[7:]
        key = _cache_key(filename)
        if key in _memory_cache:
            cached = _memory_cache[key]
            pages = cached["pages"]
            index = cached["index"]
            logger.info(f"Using memory-cached file: {filename}")
        else:
            raise ValueError(f"Uploaded file '{filename}' is no longer in memory. Please re-upload it.")
    else:
        logger.info(f"Processing document: {doc_url} ({len(questions)} questions)")

        # Check memory cache
        key = _cache_key(doc_url)
        if key in _memory_cache:
            cached = _memory_cache[key]
            pages = cached["pages"]
            index = cached["index"]
            logger.info(f"Loaded from memory cache ({len(pages)} chunks)")
        else:
            # Check disk cache
            cached = _load_disk_cache(key)
            if cached:
                pages = cached["pages"]
                index = cached["index"]
                logger.info(f"Loaded from disk cache ({len(pages)} chunks)")
                _memory_cache[key] = {"pages": pages, "index": index}
            else:
                # Parse document
                logger.info("Parsing document...")
                pages = download_and_parse(doc_url)

                if not pages or len(" ".join(pages)) < 10:
                    raise ValueError("Document is empty or could not be parsed.")

                logger.info(f"Parsed {len(pages)} chunks. Generating embeddings...")
                embeddings = get_embeddings(tuple(pages))
                index = build_faiss_index(np.array(embeddings, dtype=np.float32))

                _save_disk_cache(key, pages, np.array(embeddings, dtype=np.float32))
                _memory_cache[key] = {"pages": pages, "index": index}

    # Answer questions in parallel
    max_workers = min(8, len(questions)) if questions else 1
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        answers = list(
            executor.map(lambda q: _answer_question(q, pages, index), questions)
        )

    logger.info("Done.")
    return answers


def process_file_and_answer(file_path: str, file_ext: str, original_name: str, questions: list[str]) -> list[str]:
    """
    RAG pipeline for an already-saved local file (from upload).
    Parses the file, embeds it, and answers questions via Groq.
    Uses original_name as cache key so repeated uploads of the same file are fast.
    """
    from document_parser import parse_pdf, parse_docx, parse_image, parse_pptx, parse_excel

    logger.info(f"Processing uploaded file: {original_name} ({len(questions)} questions)")

    SUPPORTED = {"pdf", "docx", "jpg", "jpeg", "png", "bmp", "gif", "tiff", "pptx", "xlsx", "xls"}
    if file_ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type: .{file_ext}. Supported: {', '.join(sorted(SUPPORTED))}")

    # Use filename-based cache key (no disk cache for uploads — content may differ)
    cache_key = hashlib.md5(original_name.encode()).hexdigest()
    if cache_key in _memory_cache:
        cached = _memory_cache[cache_key]
        pages = cached["pages"]
        index = cached["index"]
        logger.info(f"Loaded from memory cache ({len(pages)} chunks)")
    else:
        # Parse
        if file_ext == "pdf":
            pages = parse_pdf(file_path)
        elif file_ext == "docx":
            pages = parse_docx(file_path)
        elif file_ext in ("jpg", "jpeg", "png", "bmp", "gif", "tiff"):
            pages = parse_image(file_path)
        elif file_ext == "pptx":
            pages = parse_pptx(file_path)
        elif file_ext in ("xlsx", "xls"):
            pages = parse_excel(file_path)
        else:
            raise ValueError(f"Unsupported file type: .{file_ext}")

        if not pages or len(" ".join(pages)) < 10:
            raise ValueError("Document appears to be empty or unreadable.")

        logger.info(f"Parsed {len(pages)} chunks. Generating embeddings...")
        embeddings = get_embeddings(tuple(pages))
        index = build_faiss_index(np.array(embeddings, dtype=np.float32))
        _memory_cache[cache_key] = {"pages": pages, "index": index}

    max_workers = min(8, len(questions)) if questions else 1
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        answers = list(executor.map(lambda q: _answer_question(q, pages, index), questions))

    logger.info("Upload processing done.")
    return answers
