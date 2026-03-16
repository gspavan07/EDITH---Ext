import os
import json
import logging
import tempfile
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Header
from pydantic import BaseModel
from dotenv import load_dotenv
from retrieval import process_and_answer, process_file_and_answer
from embeddings import get_embeddings

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Pre-load the embedding model at startup to avoid cold start latency."""
    logging.info("Warming up embedding model...")
    get_embeddings(("warmup query",))
    logging.info("Doc engine ready.")
    yield


app = FastAPI(
    title="EDITH Doc Engine",
    description="Document Q&A powered by Groq",
    lifespan=lifespan
)


# Token from environment variable
DOC_SERVICE_TOKEN = os.getenv("DOC_SERVICE_TOKEN", "")


def verify_token(authorization: str = Header()):
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header format.")
    token = authorization.split(" ", 1)[1]
    if DOC_SERVICE_TOKEN and token != DOC_SERVICE_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid token.")
    return token


class DocQueryRequest(BaseModel):
    documents: str          # URL of the document
    questions: list[str]   # List of questions to answer


@app.post("/api/v1/doc/run")
def run_doc_query(req: DocQueryRequest):
    """
    Process a document URL and answer a list of questions using RAG + Groq.
    """
    if not req.documents or not req.documents.strip():
        raise HTTPException(status_code=400, detail="'documents' field (URL) is required.")
    if not req.questions:
        raise HTTPException(status_code=400, detail="'questions' list cannot be empty.")

    try:
        answers = process_and_answer(req.documents.strip(), req.questions)
        return {"answers": answers}
    except ValueError as e:
        logging.warning(f"Document error: {e}")
        return {"answers": [str(e)] * len(req.questions)}
    except Exception as e:
        logging.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error while processing document.")


@app.get("/health")
def health():
    return {"status": "ok", "service": "EDITH Doc Engine"}


@app.post("/api/v1/doc/upload")
async def run_doc_upload(file: UploadFile = File(...), questions: str = Form(...)):
    """
    Process an uploaded file and answer a list of questions using RAG + Groq.
    - file: any supported document (PDF, DOCX, image, PPTX, XLSX)
    - questions: JSON-encoded list of question strings
    """
    try:
        question_list: list[str] = json.loads(questions)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="'questions' must be a valid JSON array of strings.")

    if not question_list:
        raise HTTPException(status_code=400, detail="'questions' list cannot be empty.")

    # Determine file extension
    original_name = file.filename or "upload"
    ext = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    if not ext:
        raise HTTPException(status_code=400, detail="Could not determine file type from filename.")

    # Save to a temp file
    content = await file.read()
    with tempfile.NamedTemporaryFile(suffix=f".{ext}", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        answers = process_file_and_answer(tmp_path, ext, original_name, question_list)
        return {"answers": answers}
    except ValueError as e:
        logging.warning(f"Upload doc error: {e}")
        return {"answers": [str(e)] * len(question_list)}
    except Exception as e:
        logging.error(f"Unexpected upload error: {e}")
        raise HTTPException(status_code=500, detail="Internal server error processing uploaded file.")
    finally:
        import os as _os
        _os.unlink(tmp_path)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
