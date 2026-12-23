"""Evaluate top-three passages. Only the questions reach the retriever."""
import argparse
import json
from retrieval import KB, MODEL, Retriever

EXPECTED = [
    ["D01-why-the-eta-changes", "D01-a-rider-is-making-another-stop",
     "D03-report-a-late-delivery-or-missing-item"],
    ["D02-cancellation-after-confirmation", "D01-cancelling-a-delayed-order"],
    ["D03-report-a-late-delivery-or-missing-item"],
    ["D04-why-a-small-order-fee-appears"],
    ["D05-why-priority-may-be-missing"],
    ["D06-order-for-later-or-collect-in-person"],
    ["D07-release-of-a-hold-after-a-failed-cashless-payment"],
    [],
]


def evaluate(baseline=False):
    cases = [line.strip("|").split("|") for line in
             (KB / "README.md").read_text(encoding="utf8").splitlines()
             if line.startswith("| ") and not line.startswith("| Question ")]
    retriever = Retriever(baseline=baseline)
    available = set(retriever.collection.get()["ids"])
    results = []
    for (question, sources, check), required in zip(cases, EXPECTED, strict=True):
        docs = {cid[:3] for cid in required}
        if not set(required) <= available or (docs and docs != set(sources.strip().split(", "))):
            raise ValueError("Check evaluation labels for " + question)
        hits = retriever.search(question.strip())
        ids = [h["id"] for h in hits]
        missing = sorted(set(required) - set(ids))
        missing_docs = sorted(docs - {h["metadata"]["document_id"] for h in hits})
        results.append(dict(question=question.strip(), check=check.strip(), required=required,
                            missing=missing, missing_documents=missing_docs, hits=hits))
        print(question.strip(), [(h["id"],h["similarity"]) for h in hits], "missing", missing)
    known = [r for r in results if r["required"]]
    summary = dict(model=MODEL, k=3, collection=retriever.collection.name,
                   answerable=len(known), unsupported=len(results)-len(known),
                   all_documents=sum(not r["missing_documents"] for r in known),
                   all_passages=sum(not r["missing"] for r in known),
                   any_passage=sum(len(r["missing"]) < len(r["required"]) for r in known))
    print(summary)
    filename = "retrieval_baseline.json" if baseline else "retrieval_results.json"
    (KB / filename).write_text(
        json.dumps(dict(summary=summary, results=results), indent=2, ensure_ascii=False)+"\n",
        encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", action="store_true")
    evaluate(parser.parse_args().baseline)
