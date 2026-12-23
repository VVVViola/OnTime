"""Run live HTTP checks against the local FastAPI service. Each question calls Gemini."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
import time

import httpx
from evaluate import EXPECTED, KB

ROOT = KB.parent
OUT = ROOT / "evaluation"
BASE = "http://127.0.0.1:8000"
CHUNKS = {c["id"]: c for c in json.loads((KB / "processed/chunks.json").read_text(encoding="utf8"))}


def cases():
    lines = [line.strip("|").split("|") for line in
             (KB / "README.md").read_text(encoding="utf8").splitlines()
             if line.startswith("| ") and not line.startswith("| Question ")]
    for (question, _, check), required in zip(lines, EXPECTED, strict=True):
        yield question.strip(), check.strip(), required
    yield ("If I miss my self-pickup window, must the store keep my food?",
           "Missed collection counts as cancellation. No obligation to hold food.",
           ["D02-missed-self-pickup"])
    yield ("Can a restaurant reject my booking if the driver cannot reach my address outside its service area?",
           "An address outside the delivery area may prevent processing.",
           ["D02-why-an-order-may-not-be-processed"])


def run(item):
    number, (question, criterion, required) = item
    row = dict(number=number, question=question, criterion=criterion, required=required)
    start = time.perf_counter()
    try:
        response = httpx.post(BASE+"/ask", json={"question":question}, timeout=140, trust_env=False)
        data = response.json()
        row.update(status=response.status_code, response=data)
        if response.status_code == 200:
            ids = [p["id"] for p in data["retrieved"]]
            row["retrieval_complete"] = set(required) <= set(ids) if required else None
            row["citations_valid"] = (bool(data["citations"]) and set(data["citations"]) <= set(ids)
                and all(CHUNKS[p["id"]]["metadata"]["url"] == p["url"] for p in data["retrieved"])) if required else None
            row["abstention_correct"] = data["insufficient_evidence"] == (not required)
    except httpx.HTTPError as exc:
        row.update(status=0, error=type(exc).__name__)
    row["seconds"] = round(time.perf_counter()-start, 2)
    print(number,row["status"],row["seconds"],flush=True)
    return row


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with httpx.Client(base_url=BASE, trust_env=False, timeout=20) as client:
        prediction = client.post("/predict", json=json.loads((ROOT/"sample_request.json").read_text()))
        checks = {
            "health": client.get("/health").json()["status"] == "ok",
            "metadata": len(client.get("/model-info").json()["selected_features"]) == 15,
            "prediction": prediction.json() == json.loads((ROOT/"sample_response.json").read_text()),
            "bad_order": client.post("/predict", json={}).status_code == 422,
            "invalid_questions": all(client.post("/ask", json=q).status_code == 422 for q in
               [{},{"question":"  "},{"question":"x"*801},{"question":"x","extra":1}]),
        }
    print(checks,flush=True)
    report = dict(started=datetime.now(timezone.utc).isoformat(), checks=checks, results=[])
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(run, enumerate(cases(), 1)):
            report["results"].append(row)
            (OUT/"end_to_end.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
    rows = report["results"]
    assert all(checks.values()) and all(r["status"] == 200 and r["abstention_correct"]
        and r["retrieval_complete"] is not False and r["citations_valid"] is not False for r in rows)
