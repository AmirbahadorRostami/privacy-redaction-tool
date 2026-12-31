"""Export labeled scanner decisions as Laya trainer examples.

Each accepted decision becomes one JSONL line holding the exact inference payload
and a separate expected action. Every decision, accepted or rejected, has one
manifest row. The manifest copies supplied identifiers, reasons and provenance, and
holds hashes in place of document text and quotes.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from .benchmark_validation import _unique_fields
from .contracts import ACTIONS, CATEGORIES, ContractError, _label, _require, _utf8
from .detectors.laya import HEAD_MAX_LEN, LAYA_REVISION, MAX_LEN, serialize_candidate
from .laya_runtime import (MODEL_REVISION, PACKAGE_VERSION, LocalLayaRuntime, RuntimeFailure,
                           TokenOverflow)
from .policy import load_policy
from .scanner import MAX_INPUT_CHARS, SCANNER_REVISION, scan

BUNDLE_FIELDS = {"schema_version", "policy_id", "policy_revision", "scanner_revision",
                 "groups", "documents"}
DOCUMENT_FIELDS = {"document_id", "group_id", "text", "provenance", "decisions"}
DECISION_FIELDS = {"row_id", "candidate_id", "start", "end", "category", "quote", "action"}
PROVENANCE_FIELDS = {"source", "source_revision", "source_split", "source_row", "license",
                     "transformation"}


def _identifier(value, field):
    _label(value, field)
    _utf8(value, field)


def _fields(record, names, field):
    _require(type(record) is dict and set(record) == names, field)


def _read_groups(groups):
    _require(type(groups) is dict, "groups")
    for group_id, group in groups.items():
        _identifier(group_id, "group ID")
        _require(type(group) is dict and group.get("status") in ("accepted", "rejected"),
                 "group status")
        rejected = group["status"] == "rejected"
        _fields(group, {"status", "reason"} if rejected else {"status"}, "group fields")
        if rejected:
            _identifier(group["reason"], "group reason")
    return groups


def _check_bundle(bundle, policy):
    """Refuse the whole bundle when its identities or pins are ambiguous."""
    _fields(bundle, BUNDLE_FIELDS, "decision bundle fields")
    _require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1,
             "decision bundle version")
    _require((bundle["policy_id"], bundle["policy_revision"]) == (policy.policy_id, policy.revision),
             "decision bundle policy")
    _require(bundle["scanner_revision"] == SCANNER_REVISION, "decision bundle scanner")
    groups = _read_groups(bundle["groups"])
    _require(type(bundle["documents"]) is list, "documents")
    document_ids, row_ids = set(), set()
    for document in bundle["documents"]:
        _fields(document, DOCUMENT_FIELDS, "document fields")
        _identifier(document["document_id"], "document ID")
        _require(document["document_id"] not in document_ids, "duplicate document ID")
        document_ids.add(document["document_id"])
        _identifier(document["group_id"], "document group")
        _require(document["group_id"] in groups, "document group")
        _require(type(document["text"]) is str, "document text")
        provenance = document["provenance"]
        _require(type(provenance) is dict and "source" in provenance
                 and set(provenance) <= PROVENANCE_FIELDS, "provenance fields")
        for value in provenance.values():
            _identifier(value, "provenance value")
        _require(type(document["decisions"]) is list, "decisions")
        for decision in document["decisions"]:
            _require(type(decision) is dict, "decision")
            row_id = decision.get("row_id")
            _identifier(row_id, "row ID")
            _require(row_id not in row_ids, "duplicate row ID")
            row_ids.add(row_id)
    return groups


def _candidates(text):
    """Return scanner candidates by ID, or None when inference would refuse the text."""
    try:
        _utf8(text, "text")
    except ContractError:
        return None
    if len(text) > MAX_INPUT_CHARS:
        return None
    return {candidate.candidate_id: candidate for candidate in scan(text)}


def _match(decision, candidates, text):
    """Return the scanner candidate a decision names and the reason it is unusable, if any."""
    if set(decision) != DECISION_FIELDS:
        return None, "INVALID_FIELDS"
    candidate_id = decision["candidate_id"]
    candidate = candidates.get(candidate_id) if type(candidate_id) is str else None
    if (candidate is None or type(decision["start"]) is not int or type(decision["end"]) is not int
            or (decision["start"], decision["end"], decision["category"])
            != (candidate.start, candidate.end, candidate.category)):
        return None, "NOT_A_SCANNER_CANDIDATE"
    if decision["quote"] != text[candidate.start:candidate.end]:
        return candidate, "SLICE_MISMATCH"
    if type(decision["action"]) is not str or decision["action"] not in ACTIONS:
        return candidate, "INVALID_ACTION"
    return candidate, None


def _example(text, candidate, action, policy, runtime, limits):
    payload = serialize_candidate(text, candidate, policy)
    runtime.check_budget(payload["state"], payload["questions"], **limits)
    # Keep key order: the tokenizer sees this state as JSON text.
    line = json.dumps({**payload, "expected": {"action": action}}, ensure_ascii=False)
    return line.encode("utf-8")


def export(bundle, policy, runtime, *, max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN):
    """Return trainer JSONL bytes and a manifest that accounts for every decision.

    A bad decision is rejected on its own. Ambiguous identities, stale pins and an
    unavailable tokenizer stop the export.
    """
    groups = _check_bundle(bundle, policy)
    limits = {"max_len": max_len, "head_max_len": head_max_len}
    _require(all(type(value) is int and value > 0 for value in limits.values()), "token limits")
    lines, rows, undecided = [], [], 0

    for document in bundle["documents"]:
        text = document["text"]
        rejected_group = groups[document["group_id"]]["status"] == "rejected"
        candidates = None if rejected_group else _candidates(text)
        blocked = ("GROUP_REJECTED" if rejected_group
                   else "INVALID_TEXT" if candidates is None else None)
        matches = [(None, blocked) if blocked else _match(decision, candidates, text)
                   for decision in document["decisions"]]
        claimed = Counter(candidate.candidate_id for candidate, _ in matches if candidate)
        undecided += len(candidates or ()) - len(claimed)

        for decision, (candidate, reason) in zip(document["decisions"], matches, strict=True):
            if candidate and claimed[candidate.candidate_id] > 1:
                reason = "DUPLICATE_DECISION"
            if not reason:
                try:
                    line = _example(text, candidate, decision["action"], policy, runtime, limits)
                except TokenOverflow:
                    reason = "TOKEN_LIMIT"
            row = {"row_id": decision["row_id"], "document_id": document["document_id"],
                   "group_id": document["group_id"], "provenance": document["provenance"],
                   "status": "rejected" if reason else "accepted"}
            if reason:
                row["reason"] = reason
            else:
                lines.append(line)
                row.update(line=len(lines), candidate_id=candidate.candidate_id,
                           start=candidate.start, end=candidate.end, category=candidate.category,
                           rule_id=candidate.rule_id, action=decision["action"],
                           text_sha256=sha256(text.encode("utf-8")).hexdigest(),
                           example_sha256=sha256(line).hexdigest())
            rows.append(row)

    data = b"".join(line + b"\n" for line in lines)
    accepted = [row for row in rows if row["status"] == "accepted"]
    actions = Counter(row["action"] for row in accepted)
    categories = Counter(row["category"] for row in accepted)
    manifest = {
        "schema_version": 1,
        "policy_id": policy.policy_id, "policy_revision": policy.revision,
        "scanner_revision": SCANNER_REVISION, "serializer_revision": LAYA_REVISION,
        "tokenizer_revision": MODEL_REVISION, "laya_version": PACKAGE_VERSION, **limits,
        "examples_sha256": sha256(data).hexdigest(),
        "counts": {
            "decisions": len(rows), "accepted": len(accepted),
            "rejected": len(rows) - len(accepted),
            "by_reason": dict(sorted(Counter(row["reason"] for row in rows
                                             if "reason" in row).items())),
            "by_action": {action: actions[action] for action in ACTIONS},
            "by_category": {category: categories[category] for category in CATEGORIES},
            "undecided_candidates": undecided,
        },
        "groups": groups, "rows": rows,
    }
    return data, manifest


def _publish(output, data, manifest):
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".training-export-", dir=output.parent) as staging:
        directory = Path(staging) / "export"
        directory.mkdir(mode=0o700)
        (directory / "examples.jsonl").write_bytes(data)
        (directory / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        _require(not output.exists(), "output directory: already exists")
        directory.rename(output)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--decisions", required=True, type=Path, help="Labeled decision bundle.")
    parser.add_argument("--policy", type=Path, default=Path("config/privacy-policy-v1.0.json"))
    parser.add_argument("--model", required=True, type=Path, help="Pinned base Laya directory.")
    parser.add_argument("--assets", required=True, type=Path, help="Local Laya inventory.")
    parser.add_argument("--device", choices=("mps", "cpu"), default="mps")
    parser.add_argument("--output-dir", required=True, type=Path, help="New local directory.")
    args = parser.parse_args(argv)
    try:
        _require(not args.output_dir.exists(), "output directory: already exists")
        raw = args.decisions.read_bytes()
        bundle = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_fields)
        runtime = LocalLayaRuntime(args.model, args.assets, device=args.device)
        data, manifest = export(bundle, load_policy(args.policy), runtime)
        _require(manifest["counts"]["accepted"] > 0, "export: no accepted decisions")
        _publish(args.output_dir, data,
                 {**manifest, "decisions_sha256": sha256(raw).hexdigest()})
    except RuntimeFailure:
        print("Local Laya tokenizer unavailable", file=sys.stderr)
        return 2
    except ContractError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError):
        print("Could not read the decisions or publish the export", file=sys.stderr)
        return 2
    counts = manifest["counts"]
    print(f"Export: {counts['accepted']} accepted, {counts['rejected']} rejected.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
