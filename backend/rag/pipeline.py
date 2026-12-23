"""Serve citation-checked answers from the local index and Gemini."""
import re
from threading import Lock

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .generator import generate, model_name

router = APIRouter()
_lock = Lock()
_index = None


class Question(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    question: str = Field(min_length=1, max_length=800,
                          examples=["Can I schedule lunch for tomorrow?"])


class Passage(BaseModel):
    id: str
    heading: str
    url: str
    similarity: float


class Answer(BaseModel):
    answer: str
    insufficient_evidence: bool
    citations: list[str]
    retrieved: list[Passage]
    model: str


def search(question):
    global _index
    with _lock:
        if _index is None:
            from .retrieval import Retriever
            _index = Retriever()
        return _index.search(question, k=3)


def checked_answer(text, hits):
    passages = [Passage(id=h["id"], heading=h["metadata"]["heading"],
                        url=h["metadata"]["url"], similarity=h["similarity"]) for h in hits]
    text = (text or "").strip()
    missing = text.rstrip(".").upper() == "INSUFFICIENT"
    citations = list(dict.fromkeys(re.findall(r"\[([^\[\]]+)\]", text)))
    if missing:
        text = ("The available GrabFood Malaysia sources do not establish this. "
                "Please contact Grab Support through the in-app Help Centre for confirmation.")
    elif not citations or not set(citations) <= {p.id for p in passages}:
        raise HTTPException(502, "The generated answer has missing or invalid source references.")
    return Answer(answer=text, citations=citations, retrieved=passages,
                  insufficient_evidence=missing, model=model_name())


@router.post("/ask")
def ask(body: Question) -> Answer:
    """Answer an English GrabFood question. Gemini receives the question and three public excerpts."""
    try:
        hits = search(body.question)
    except Exception:
        raise HTTPException(503, "Local index unavailable. Run rag/retrieval.py --build.") from None
    try:
        text = generate(body.question, hits)
    except Exception as exc:
        status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
        if status == 429:
            raise HTTPException(429, "Gemini quota or rate limit reached.") from None
        if "timeout" in type(exc).__name__.lower() or status == 504:
            raise HTTPException(504, "Gemini request timed out.") from None
        raise HTTPException(503, "Generation unavailable. Check Gemini configuration or retry later.") from None
    return checked_answer(text, hits)
