# BRISC captions from 18 representative measurements

This derived text dataset contains two English captions for each of the 4,550 retained BRISC images: one from Gemma E4B Q4 and one from Qwen 4B Q4. Join the JSON Lines records to the existing feature tables on `sample_id`. No source images, masks, or model weights are included.

Each caption covers all nine feature families with one predefined representative value from each of the 18 algorithms. The model produces the sentence framing within a restricted grammar. The renderer inserts the exact source values and units, and verification reconstructs each caption against its source row. These captions describe computed measurements; they are not clinical reports or independently evaluated free-text factuality. The separate 72-output table remains the full numeric record.

| File | Contents |
| --- | --- |
| `gemma-e4b.jsonl.gz` | 4,550 Gemma captions |
| `qwen-4b.jsonl.gz` | 4,550 Qwen captions |
| `comparison.json` | Matched coverage, sentence-frame frequencies, and model/input provenance |
| `caption_brisc_18.py`, `compare_captions_18.py` | Local llama.cpp generation and verification code |
| `SHA256SUMS` | Checksums for the released caption files and comparison |

Both runs passed all 81,900 representative-value checks per model. Each model used three distinct sentence frames; paired captions differed in wording on all 4,550 images. The measured values are identical between models by construction.

Every JSONL row contains `sample_id`, `caption`, `model_text` (the model's sentence frame) and `provenance`. Read the gzip files directly with Python:

```python
import gzip, json
with gzip.open("gemma-e4b.jsonl.gz", "rt", encoding="utf-8") as f:
    captions = {row["sample_id"]: row["caption"] for row in map(json.loads, f)}
```
