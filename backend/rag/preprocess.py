"""Build citation-ready chunks from the registered Grab Malaysia summaries."""

import json
import re
from pathlib import Path

KB = Path(__file__).resolve().parents[1] / "knowledge_base"
OUTPUT = KB / "processed" / "chunks.json"


def split_document(path, source):
    # The corpus uses one JSON-quoted string per front matter field.
    parts = path.read_text(encoding="utf-8-sig").split("---\n", 2)
    if len(parts) != 3 or parts[0]:
        raise ValueError(f"Missing front matter in {path.name}")
    fields = {}
    for line in parts[1].splitlines():
        key, value = line.split(":", 1)
        fields[key] = json.loads(value)
    if fields != {k: v for k, v in source.items() if k != "file"}:
        raise ValueError(f"Source catalogue mismatch in {path.name}")

    sections = re.split(r"^##[ \t]+(.+)$", parts[2], flags=re.MULTILINE)
    if len(sections) < 3 or not re.fullmatch(r"# [^\n]+", sections[0].strip()):
        raise ValueError(f"Expected one title followed by subsections in {path.name}")
    for heading, body in zip(sections[1::2], sections[2::2]):
        heading = heading.strip()
        body = " ".join(body.split())
        slug = re.sub(r"[^a-z0-9]+", "-", heading.lower()).strip("-")
        if not slug or not body:
            raise ValueError(f"Empty heading or body in {path.name}")
        yield {
            "id": f"{source['document_id']}-{slug}",
            "text": f"{source['title']}\n{heading}\n{body}",
            "metadata": {**source, "heading": heading},
        }


def build_chunks(root=KB):
    sources = json.loads((root / "sources.json").read_text(encoding="utf-8-sig"))
    files = {p.relative_to(root).as_posix(): p for p in (root / "raw").glob("*.md")}
    if not files or set(files) != {s["file"] for s in sources} or len(files) != len(sources):
        raise ValueError("Register each raw Markdown file exactly once in sources.json")
    if len({s["document_id"] for s in sources}) != len(sources):
        raise ValueError("Duplicate document ID")

    chunks = []
    seen = set()
    for source in sources:
        for chunk in split_document(files[source["file"]], source):
            if chunk["id"] in seen:
                raise ValueError(f"Duplicate heading ID: {chunk['id']}")
            seen.add(chunk["id"])
            chunks.append(chunk)
    return chunks


if __name__ == "__main__":
    chunks = build_chunks()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(chunks, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Saved {len(chunks)} chunks to {OUTPUT}")
