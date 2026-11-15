"""Server GPU captioning: nine families, one representative per algorithm."""
import argparse
import csv
import hashlib
import io
import json
import re
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path
from zipfile import ZipFile

FIELDS = (
    ("F02", "image-space location", ("normalized centroid x", "normalized midline distance")),
    ("F03", "size", ("area", "equivalent diameter")),
    ("F04", "shape", ("circularity", "signed log Hu moment 1")),
    ("F05", "boundary", ("mean boundary gradient", "multiscale gradient heterogeneity")),
    ("F06", "intensity and texture", ("median gray level", "GLCM contrast")),
    ("F07", "internal architecture proxies", ("dark subregion fraction", "texture cluster entropy")),
    ("F08", "relative T1 intensity", ("tumor-to-reference mean ratio", "robust reference z score")),
    ("F12", "postcontrast appearance", ("rim/core contrast", "bright fraction")),
    ("F19", "slice components", ("connected-component count", "distance-peak count")),
)
SLOTS = tuple("@" + c for c in "ABCDEFGHI")
STARTS = (
    ("The descriptor profile records ", "The computed profile includes ", "The measurements describe "),
    ("Additional descriptors summarize ", "Further measurements describe ", "The profile also records "),
    ("The remaining measurements describe ", "Other computed outputs summarize ", "The profile additionally records "),
)
JOIN = (", and ", " and ")
MISSING = {"", "nan", "na", "null"}
UNITS = {"pixel2": " px²", "pixel": " px", "gray level/pixel": " gray levels/px", "bit": " bits"}


def digest(path):
    out = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8 << 20), b""):
            out.update(chunk)
    return out.hexdigest()


def inputs(path):
    with ZipFile(path) as z:
        schema = json.loads(z.read("02_Features/columns.json"))
        definitions = {d["output_column"]: d for d in schema["definitions"]}
        selected = [k for k in schema["columns_18"] if k not in schema["metadata_columns"]]
        by_algorithm = {definitions[k]["algorithm_id"]: k for k in selected}
        groups = [(by_algorithm[f + "_A"], by_algorithm[f + "_B"]) for f, _, _ in FIELDS]
        assert len(selected) == len(by_algorithm) == 18
        def table(name):
            return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))
        rows = table("02_Features/results/features_18.csv")
        full = table("02_Features/results/features_72.csv")
    source = {r["sample_id"]: r for r in full}
    records = {}
    for r in rows:
        sid = r["sample_id"]
        assert sid and sid not in records and all(r[k] == source[sid][k] for k in selected)
        pairs = [[r[k] if r[k].lower() not in MISSING else None for k in group] for group in groups]
        assert all(Decimal(v).is_finite() for pair in pairs for v in pair if v is not None)
        records[sid] = pairs
    assert len(records) == len(source) == len(rows) == len(full) == 4550
    return records, [[definitions[k]["unit"] for k in p] for p in groups]


def grammar():
    q = json.dumps
    clauses = []
    for i, starts in enumerate(STARTS):
        a, b, c = SLOTS[i * 3:i * 3 + 3]
        clauses.append(" ".join(("( " + " | ".join(map(q, starts)) + " )",
                                    q(a + ", " + b), "( " + " | ".join(map(q, JOIN)) + " )", q(c + "."))))
    return 'root ::= ' + ' " " '.join(clauses) + "\n"


def render(prose, pairs, units):
    sentences = list(re.finditer(r"[^.]+\.", prose))
    if len(sentences) != 3 or " ".join(s.group().strip() for s in sentences) != prose:
        raise ValueError("Expected exactly three neutral sentences")
    for i, match in enumerate(sentences):
        a, b, c = SLOTS[i * 3:i * 3 + 3]
        if match.group().strip() not in {s + a + ", " + b + j + c + "." for s in STARTS[i] for j in JOIN}:
            raise ValueError("Unsupported caption wording or missing placeholder")
    chunks = {}
    for slot, (_, family, labels), pair, pair_units in zip(SLOTS, FIELDS, pairs, units):
        values = [(v + UNITS.get(u, "")) if v is not None else "unavailable"
                  for v, u in zip(pair, pair_units)]
        chunks[slot] = f"{family} ({labels[0]}: {values[0]}; {labels[1]}: {values[1]})"
    return re.sub(r"@[A-I]", lambda m: chunks[m.group()], prose)


def api(port, uri, payload=None):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{uri}",
                                 data=json.dumps(payload).encode() if payload is not None else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=240) as response:
        return json.load(response)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("zip_path", type=Path)
    parser.add_argument("--model-file", type=Path)
    parser.add_argument("--alias", default="brisc-qwen4")
    parser.add_argument("--port", type=int, nargs="+", default=[19114])
    parser.add_argument("--output", type=Path, default=Path("captions_18.jsonl"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--check-input", action="store_true")
    args = parser.parse_args()
    records, units = inputs(args.zip_path)
    if args.check_input:
        print(f"Cross-checked {len(records)} IDs against the 72-output table; 9 families, 18 representatives.")
        return
    assert args.workers > 0 and (args.limit is None or 0 < args.limit <= len(records))
    assert args.model_file is not None
    if args.limit is not None:
        records = dict(list(records.items())[:args.limit])
    for port in args.port:
        assert args.alias in {m["id"] for m in api(port, "/v1/models")["data"]}
    info = {"model": args.alias, "weights_sha256": digest(args.model_file),
            "input_sha256": digest(args.zip_path), "generator_sha256": digest(Path(__file__)),
            "families": 9, "algorithm_representatives": 18}

    def verify(file):
        ids = set()
        with file.open(encoding="utf-8") as f:
            for line in f:
                item = json.loads(line)
                sid = item["sample_id"]
                assert sid in records and sid not in ids and item["provenance"] == info
                assert item["caption"] == render(item["model_text"], records[sid], units)
                ids.add(sid)
        return ids

    part = args.output.with_name(args.output.name + ".partial")
    if args.output.exists():
        assert verify(args.output) == set(records)
        print(f"Verified {len(records)} captions; already complete.")
        return
    done = verify(part) if part.exists() else set()
    constraint = grammar()
    description = "; ".join(f"{slot}: {family}, {names[0]} and {names[1]}"
                            for slot, (_, family, names) in zip(SLOTS, FIELDS))
    payload_marker = "__BRISC_VECTOR_PLACEHOLDER_0__"
    message = ("Write a compact three-sentence English caption about measured MRI slice descriptors only. "
               "Use placeholders in order; the exact values will be inserted later. Never infer a clinical "
               "finding, tumor class, or anatomy. Two measurements per slot: " + description
               + ". Measurements in slot order: " + payload_marker)
    templates = {}
    for port in args.port:
        template = api(port, "/apply-template", {"messages": [{"role": "user", "content": message}],
                                               "chat_template_kwargs": {"enable_thinking": False}})["prompt"]
        assert template.count(payload_marker) == 1
        templates[port] = template

    def generate(task):
        offset, (sid, pairs) = task
        for attempt in range(3):
            try:
                port = args.port[(offset + attempt) % len(args.port)]
                reply = api(port, "/completion", {
                    "prompt": templates[port].replace(payload_marker, json.dumps(pairs, separators=(",", ":"))),
                    "temperature": 0.35, "seed": int(hashlib.sha256(sid.encode()).hexdigest()[:7], 16),
                    "grammar": constraint, "n_predict": 110, "stream": False, "cache_prompt": True,
                })
                prose = reply["content"].strip()
                return {"sample_id": sid, "caption": render(prose, pairs, units),
                        "model_text": prose, "provenance": info}
            except (ValueError, urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)

    with part.open("a", encoding="utf-8", newline="\n") as f, ThreadPoolExecutor(args.workers) as pool:
        pending = list(enumerate((sid, pairs) for sid, pairs in records.items() if sid not in done))
        for offset in range(0, len(pending), 4 * args.workers):
            for item in pool.map(generate, pending[offset:offset + 4 * args.workers]):
                f.write(json.dumps(item, ensure_ascii=False, separators=(",", ":")) + "\n")
                f.flush()
                done.add(item["sample_id"])
                if len(done) % 100 == 0:
                    print(f"{len(done)}/{len(records)}", flush=True)
    assert verify(part) == set(records)
    part.replace(args.output)
    print(f"Verified {len(records)} captions, with all 18 exact representatives.")


if __name__ == "__main__":
    main()
