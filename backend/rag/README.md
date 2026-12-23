# GrabFood retrieval

Run from the project root in PowerShell. The existing .venv-rag is separate from
the prediction API. On a new machine create it with Python 3.13 using
`python -m venv .venv-rag` and install with
` .\.venv-rag\Scripts\python.exe -m pip install -r backend/rag/requirements.txt`.
The first build downloads the MiniLM ONNX archive. Subsequent queries run locally.

```powershell
$py = ".\.venv-rag\Scripts\python.exe"
& $py backend/rag/preprocess.py
& $py backend/rag/retrieval.py --build
& $py backend/rag/retrieval.py --query "Can I schedule lunch for tomorrow?" --k 3
& $py backend/rag/evaluate.py
& $py backend/rag/retrieval.py --baseline --build
& $py backend/rag/evaluate.py --baseline
```

Each collection stores 20 vectors of dimension 384 from all-MiniLM-L6-v2.
Chroma persists under backend/.rag_cache/chroma. The collection name depends
on the chunks and search descriptions. Rebuild after edits. Repeated builds
upsert by ID. Similarity is one minus cosine distance, not an answer probability.
For integration, instantiate Retriever once and use search(question, k=3).
Cite metadata.document_id, metadata.heading and metadata.url from supporting hits.

## Development results

| Top 3 coverage across seven supported questions | Original | With topic descriptions |
|---|---:|---:|
| All required source documents | 7/7 | 7/7 |
| At least one required passage | 6/7 | 7/7 |
| All required passages | 5/7 | 7/7 |

The original run missed the support reporting instructions for a revised ETA
and the advance ordering window. Three search descriptions in retrieval.py
clarify rider contact, customer support and scheduled meals. These descriptions
are used only for embedding. Returned evidence retains the original text.
The same questions informed these changes, so use fresh questions for a final
independent evaluation. Keep the question order in the knowledge base README
aligned with EXPECTED in evaluate.py.

Question 8 is a negative control. The nearest passage covers payment holds,
which cannot justify a refund guarantee after a 20-minute delay. A generation
stage should acknowledge insufficient evidence and offer a support route.
No answer generation or automatic abstention is evaluated here.

[Baseline rankings](../knowledge_base/retrieval_baseline.json) and
[updated rankings](../knowledge_base/retrieval_results.json) include all eight
questions, evidence text, source URLs, cosine scores and missing passage IDs.
