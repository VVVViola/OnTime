"""Run three live Gemini workflows and verify each persisted record independently."""
import json
import os
from pathlib import Path
import httpx
from agent import records

root = Path(__file__).resolve().parent
sample = json.loads((root/"sample_request.json").read_text())
cases = [
    ("prediction","How long will my order take?",["/predict","save_analysis"]),
    ("support","Does pickup incur a small order fee?",["/ask","save_analysis"]),
    ("combined","How long will my order take and who do I contact if it is late?",
     ["/predict","/ask","save_analysis"]),
]
results = []
with httpx.Client(base_url=os.getenv("API_BASE","http://127.0.0.1:8000"), timeout=230, trust_env=False) as client:
    assert "/agent" in client.get("/openapi.json").json()["paths"]
    for intent,question,tools in cases:
        payload = {"question":question}
        if "/predict" in tools:
            payload["order"] = sample
        r = client.post("/agent",json=payload)
        print(intent,r.status_code,r.json().get("detail",r.json().get("answer")),flush=True)
        r.raise_for_status()
        data = r.json()
        assert data["intent"] == intent and data["tools"] == tools
        if "/predict" in tools:
            assert data["prediction"] == client.post("/predict",json=sample).json()
        if "/ask" in tools:
            assert data["support"]["citations"] and not data["support"]["insufficient_evidence"]
        stored = records().find_one({"_id":data["record_id"]})
        assert stored["response"] == data and stored["request"] == {"order":None,**payload}
        results.append(dict(request=payload,response=data,verified_mongodb=True))
        print("Verified",data["record_id"],flush=True)
(root/"evaluation").mkdir(exist_ok=True)
(root/"evaluation/agent_results.json").write_text(json.dumps(results,indent=2),encoding="utf8")
