"""Verify and compare two constrained BRISC caption runs."""
import argparse
from collections import Counter
import json
from pathlib import Path
from caption_brisc_18 import digest, inputs, render


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("features", "gemma", "qwen", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    source, units = inputs(args.features)
    expected = digest(args.features)
    runs = {}
    summary = {}
    for model, path in (("brisc-gemma-e4b", args.gemma), ("brisc-qwen4", args.qwen)):
        data = {}
        variants = Counter()
        provenance = None
        with path.open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                sid = r["sample_id"]
                assert sid in source and sid not in data
                meta = r["provenance"]
                assert meta["model"] == model and meta["input_sha256"] == expected
                assert meta["families"] == 9 and meta["algorithm_representatives"] == 18
                if provenance is None:
                    provenance = meta
                assert provenance == meta
                assert r["caption"] == render(r["model_text"], source[sid], units)
                data[sid] = r["caption"]
                variants[r["model_text"]] += 1
        assert set(data) == set(source)
        runs[model] = data
        summary[model] = {"captions": len(data), "valid_complete_captions": len(data),
                          "exact_representative_values": 18 * len(data),
                          "distinct_sentence_frames": len(variants),
                          "mean_word_count": sum(len(c.split()) for c in data.values()) / len(data),
                          "most_frequent_frames": variants.most_common(3),
                          "provenance": provenance, "output_sha256": digest(path)}
    same = sum(runs["brisc-gemma-e4b"][k] == runs["brisc-qwen4"][k] for k in source)
    out = {"sample_ids_matched": len(source), "captions_exactly_equal": same,
           "captions_different_in_wording": len(source) - same, "models": summary,
           "interpretation": "Both models used restricted sentence framing; exact values were inserted "
                             "and verified by code. Coverage is a pipeline guarantee, not an independent "
                             "test of free-text model factuality or clinical validity."}
    tmp = args.output.with_suffix(".partial")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(args.output)
    print(f"Compared and verified a matched pair of captions for all {len(source)} images.")


if __name__ == "__main__":
    main()
