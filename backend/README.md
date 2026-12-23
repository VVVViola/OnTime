# Food Delivery Time API

The service loads the tuned CatBoost model for feature set G. Predictions are minutes from order placement to delivery, evaluated after rider assignment. The input must contain exactly the 15 fields shown in sample_request.json. Use the case-sensitive categories listed by GET /model-info. Route, traffic, weather and restaurant data should reflect what was known at prediction time.

## Windows setup

For a fresh checkout, start in the directory containing backend, with Python 3.13 installed.

```powershell
py -3.13 -m venv .venv-rag
.\.venv-rag\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv-rag\Scripts\python.exe backend/rag/retrieval.py --build
.\backend\start.cmd
```

The prepared workspace already has a virtual environment. Start the server once, then open http://127.0.0.1:8000/docs and try POST /predict. To run from another platform, install requirements and run python -m uvicorn main:app from backend.

## Sample request

In a second PowerShell terminal from the project root, run

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/predict -ContentType application/json -Body (Get-Content -Raw backend/sample_request.json)
```

The example uses test order ORD018577. The recorded delivery took 51 minutes. The API returns the raw estimate rounded to four decimal places and flags estimates outside the observed 10 to 180 minute range. The flag does not establish a delay or a policy entitlement. Invalid or extra input fields return HTTP 422.

## Reproduce prediction checks

With the server running, use the original Colab exports Food_Delivery_Backup.zip and Final_Evaluation.zip in Downloads, or pass their directory as an argument.

```powershell
.\.venv-rag\Scripts\python.exe backend/verify.py
```

The script checks the exported test predictions by order ID and tests selected cases over HTTP. The ZIP archives are only needed for verification.

## Container

From backend, build with docker build -t delivery-api . and run with docker run --env-file .env --rm -p 127.0.0.1:8000:8000 delivery-api.

## GrabFood support

For a fresh installation copy backend/.env.example to backend/.env only if it does not exist.
Set GEMINI_API_KEY locally. Keep .env private. The model defaults to Gemini 3.1 Flash-Lite.
The initial index build downloads the MiniLM ONNX model. The prediction endpoint can run without a Gemini key.

Open http://127.0.0.1:8000/docs or send this English example from PowerShell.

```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/ask -ContentType application/json -Body '{"question":"Does pickup incur a small order fee?"}' | ConvertTo-Json -Depth 5
```

The server sends the question and three public excerpts to Gemini. Avoid personal or payment details.
The retrieved list includes all three candidates. The citations list contains only identifiers in the answer.
Resolve each ID against retrieved for its heading and URL. Similarity is a cosine score.
The server checks citation membership. Verify factual support separately.
An insufficient_evidence response uses a fixed support message and no citations.
HTTP 422 indicates invalid input, 429 a quota limit, 502 invalid citations, 503 an unavailable index or generator and 504 a timeout.

With the server running, run the following command from the project root to replace
evaluation/end_to_end.json with a fresh run. This sends ten questions to Gemini and may use quota.
Keep a copy of any earlier run before repeating. Review each answer against its criterion
and the cited text in knowledge_base/processed/chunks.json.

```powershell
.\.venv-rag\Scripts\python.exe backend/rag/evaluate_rag.py
```

## Delivery agent

From the project root on Windows run `backend\start-agent.cmd` and open
http://127.0.0.1:8010/docs. The launcher reuses local MongoDB if available.
It can start mongod from PATH or the local workspace copy. Use Ctrl+C to stop
the demo. Keep .local-mongo and virtual environments outside submission archives.
Local MongoDB listens on loopback without authentication. Use synthetic examples only.
For a separate deployment set MONGODB_URI and MONGODB_DATABASE in backend/.env.
For the two-service development stack run `docker compose up --build` at the
project root, after freeing port 8000. This uses the internal mongo service.

POST /agent accepts question and optional order (same fields as POST /predict).
Swagger includes a combined example. Gemini sees the question and selects a validated
intent, with a separate English search query if needed. The backend invokes the
corresponding FastAPI endpoints via in-process ASGI HTTP. The final answer preserves
the model estimate and the cited support text. The duration starts at order placement.
No live tracking or refund decision is made. Each successful call inserts one record
with the request, timestamp, tool list and response into delivery.analyses.
The response record_id is the MongoDB string _id. Retrying a successful request
creates a new record. No public history listing is exposed.

Run these checks at the project root. The second test uses live Gemini quota and
writes three synthetic records. Its output is evaluation/agent_results.json.

```powershell
.\.venv-rag\Scripts\python.exe -m unittest backend.test_agent backend.rag.test_api
$env:API_BASE="http://127.0.0.1:8010"
.\.venv-rag\Scripts\python.exe backend/verify_agent.py
```
