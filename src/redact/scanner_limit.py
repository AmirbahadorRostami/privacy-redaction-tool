"""Score the rule "redact everything the scanner proposes" on development prompts.

The result is the best exposure any detector limited to scanner candidates can reach,
and the damage to needed details when nothing decides what to keep. Output holds
counts only, never prompt text.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from .batch import _read_input_rows
from .benchmark_validation import _unique_fields
from .contracts import (ContractError, Detection, DetectorConfig, Finding, RunRecord, _require,
                        validate)
from .evaluate import score_previews
from .render import preview
from .scanner import SCANNER_REVISION, scan

LIMIT_ID = "redact-all-candidates"


def _attempt(row, config):
    text, prompt_id = row["text"], row["prompt_id"]
    findings = tuple(Finding(c.candidate_id, c.start, c.end, c.category, "REDACT", c.rule_id)
                     for c in scan(text))
    detection = Detection(LIMIT_ID, config, prompt_id, sha256(text.encode("utf-8")).hexdigest(),
                          "COMPLETE", findings)
    validated = validate(text, detection, input_revision=prompt_id, config=config)
    rendered = preview(text, validated, input_revision=prompt_id, config=config)
    return RunRecord(LIMIT_ID, prompt_id, detection, rendered)


def measure(prompts, annotations):
    """Return the shared preview scores with every scanner candidate redacted."""
    # Held-out labels stay closed until the follow-up predictions are archived.
    _require(bool(prompts) and all(row["split"] == "dev" for row in prompts),
             "development-only prompts")
    config = DetectorConfig(LIMIT_ID, SCANNER_REVISION, annotations["policy_id"],
                            annotations["policy_revision"])
    records = [_attempt(row, config) for row in prompts]
    report = score_previews({"schema_version": 1, "prompts": prompts}, annotations, records,
                            configurations={config: LIMIT_ID}, split="dev")
    return {"scanner_revision": SCANNER_REVISION, "prompts": len(records),
            "candidates": sum(len(record.detection.findings) for record in records),
            **report["configurations"][LIMIT_ID]["valid_preview_scores"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Input-only development JSONL.")
    parser.add_argument("--annotations", type=Path, required=True,
                        help="Accepted development labels.")
    args = parser.parse_args(argv)
    try:
        prompts = list(_read_input_rows(args.inputs.read_bytes()).values())
        # Refuse a held-out export before opening any labels.
        _require(all(row["split"] == "dev" for row in prompts), "development-only prompts")
        annotations = json.loads(args.annotations.read_bytes(), object_pairs_hook=_unique_fields)
        result = measure(prompts, annotations)
    except ContractError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, UnicodeError, ValueError, TypeError, KeyError):
        print("Invalid scanner limit input", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
