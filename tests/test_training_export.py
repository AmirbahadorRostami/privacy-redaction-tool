"""Fictional trainer-export behavior with a fake only at the tokenizer boundary."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

import pytest

from redact import training_export
from redact.contracts import ContractError
from redact.detectors.laya import serialize_candidate
from redact.laya_runtime import RuntimeFailure, TokenOverflow
from redact.policy import load_policy
from redact.scanner import SCANNER_REVISION, scan
from redact.training_export import export

POLICY_PATH = Path(__file__).parents[1] / "config/privacy-policy-v1.0.json"
POLICY = load_policy(POLICY_PATH)
REPEATED = "😀 My birthday is May 12. The deadline is May 12."


class Budget:
    """Records preflight requests and overflows on chosen source text."""

    def __init__(self, overflow=None, failure=None):
        self.overflow, self.failure, self.calls = overflow, failure, []

    def check_budget(self, state, questions, **limits):
        self.calls.append((deepcopy(state), deepcopy(questions), limits))
        if self.failure:
            raise self.failure
        if state["text"] == self.overflow:
            raise TokenOverflow()


def make_document(document_id, text, actions, *, group_id="g1"):
    candidates = scan(text)
    assert len(candidates) == len(actions)
    return {
        "document_id": document_id, "group_id": group_id, "text": text,
        "provenance": {"source": "fictional-fixture", "license": "project"},
        "decisions": [
            {"row_id": f"{document_id}-{c.candidate_id}", "candidate_id": c.candidate_id,
             "start": c.start, "end": c.end, "category": c.category,
             "quote": text[c.start:c.end], "action": action}
            for c, action in zip(candidates, actions)
        ],
    }


def bundle(*documents, **groups):
    return {
        "schema_version": 1, "policy_id": POLICY.policy_id, "policy_revision": POLICY.revision,
        "scanner_revision": SCANNER_REVISION,
        "groups": {"g1": {"status": "accepted"}, **groups},
        "documents": list(documents),
    }


def run(document, runtime=None, **limits):
    data, manifest = export(document, POLICY, runtime or Budget(), **limits)
    return [json.loads(line) for line in data.decode("utf-8").splitlines()], manifest


def reasons(manifest):
    return {row["row_id"]: row.get("reason") for row in manifest["rows"]}


def test_repeated_unicode_values_keep_their_own_action_and_match_inference_exactly():
    rows, manifest = run(bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"])))

    assert [row["expected"] for row in rows] == [{"action": "REDACT"}, {"action": "KEEP"}]
    for row, candidate in zip(rows, scan(REPEATED), strict=True):
        assert set(row) == {"state", "questions", "expected"}
        # Key order reaches the tokenizer, so compare serialized text as well as values.
        inference = serialize_candidate(REPEATED, candidate, POLICY)
        assert json.dumps({k: row[k] for k in ("state", "questions")}) == json.dumps(inference)
    assert rows[0]["state"]["candidate"]["start"] != rows[1]["state"]["candidate"]["start"]
    assert manifest["counts"]["accepted"] == 2


def test_target_and_metadata_stay_out_of_the_model_input():
    document = make_document("secret-document", REPEATED, ["REDACT", "KEEP"], group_id="secret-group")
    runtime = Budget()
    rows, _ = run(bundle(document, **{"secret-group": {"status": "accepted"}}), runtime)

    for row in rows:
        model_input = json.dumps([row["state"], row["questions"]])
        assert "secret-" not in model_input and "fictional-fixture" not in model_input
    assert [call[0] for call in runtime.calls] == [row["state"] for row in rows]
    assert runtime.calls[0][2] == {"max_len": 4096, "head_max_len": 192}


@pytest.mark.parametrize(("change", "reason"), [
    ({"quote": "June 3"}, "SLICE_MISMATCH"),
    ({"start": 0}, "NOT_A_SCANNER_CANDIDATE"),
    ({"end": 10_000}, "NOT_A_SCANNER_CANDIDATE"),
    ({"start": 17.0}, "NOT_A_SCANNER_CANDIDATE"),
    ({"category": "PERSON"}, "NOT_A_SCANNER_CANDIDATE"),
    ({"candidate_id": "c2"}, "NOT_A_SCANNER_CANDIDATE"),
    ({"action": "MASK"}, "INVALID_ACTION"),
    ({"action": None}, "INVALID_ACTION"),
    ({"reviewer_note": "private birthday"}, "INVALID_FIELDS"),
])
def test_bad_decision_is_rejected_without_dropping_its_neighbor(change, reason):
    document = make_document("d1", REPEATED, ["REDACT", "KEEP"])
    document["decisions"][0].update(change)
    rows, manifest = run(bundle(document))

    assert [row["expected"]["action"] for row in rows] == ["KEEP"]
    assert reasons(manifest) == {"d1-c1": reason, "d1-c2": None}


def test_missing_action_is_rejected():
    document = make_document("d1", REPEATED, ["REDACT", "KEEP"])
    del document["decisions"][0]["action"]
    assert reasons(run(bundle(document))[1])["d1-c1"] == "INVALID_FIELDS"


def test_two_decisions_for_one_occurrence_are_both_rejected():
    document = make_document("d1", REPEATED, ["REDACT", "KEEP"])
    document["decisions"].append({**document["decisions"][0], "row_id": "again", "action": "KEEP"})
    rows, manifest = run(bundle(document))
    assert len(rows) == 1
    assert reasons(manifest) == {"d1-c1": "DUPLICATE_DECISION", "d1-c2": None,
                                 "again": "DUPLICATE_DECISION"}


def test_rejected_groups_overflow_and_unusable_text_are_reconciled():
    fits = "My birthday is May 12."
    overflow = "Born June 3."
    long_document = make_document("long", fits, ["REDACT"])
    long_document["text"] = fits + " " * 1200
    broken = make_document("broken", fits, ["REDACT"])
    broken["text"] = fits + "\ud800"
    document = bundle(
        make_document("ok", fits, ["REDACT"]),
        make_document("excluded", fits, ["REDACT"], group_id="g2"),
        make_document("big", overflow, ["REDACT"]), long_document, broken,
        g2={"status": "rejected", "reason": "benchmark near-duplicate"},
    )
    runtime = Budget(overflow=overflow)
    rows, manifest = run(document, runtime)

    assert len(rows) == 1
    assert reasons(manifest) == {"ok-c1": None, "excluded-c1": "GROUP_REJECTED",
                                 "big-c1": "TOKEN_LIMIT", "long-c1": "INVALID_TEXT",
                                 "broken-c1": "INVALID_TEXT"}
    counts = manifest["counts"]
    assert (counts["decisions"], counts["accepted"], counts["rejected"]) == (5, 1, 4)
    assert counts["by_reason"] == {"GROUP_REJECTED": 1, "INVALID_TEXT": 2, "TOKEN_LIMIT": 1}
    assert counts["by_action"] == {"REDACT": 1, "KEEP": 0, "REVIEW": 0}
    assert counts["by_category"]["DOB"] == 1
    # Rejected groups never reach the tokenizer.
    assert len(runtime.calls) == 2


def test_manifest_locates_each_line_and_holds_no_source_text():
    document = make_document("d1", REPEATED, ["REDACT", "KEEP"])
    document["decisions"][0]["action"] = "MASK"
    data, manifest = export(bundle(document), POLICY, Budget())
    assert manifest["examples_sha256"] == sha256(data).hexdigest()
    accepted = [row for row in manifest["rows"] if row["status"] == "accepted"]
    assert accepted[0]["line"] == 1
    assert accepted[0]["example_sha256"] == sha256(data.splitlines()[0]).hexdigest()
    assert accepted[0]["provenance"] == {"source": "fictional-fixture", "license": "project"}
    assert "May 12" not in json.dumps(manifest) and "birthday" not in json.dumps(manifest)
    assert manifest["policy_revision"] == POLICY.revision
    assert (manifest["max_len"], manifest["head_max_len"]) == (4096, 192)


def test_undecided_scanner_candidates_are_counted():
    document = make_document("d1", REPEATED, ["REDACT", "KEEP"])
    document["decisions"].pop()
    assert run(bundle(document))[1]["counts"]["undecided_candidates"] == 1


@pytest.mark.parametrize("change", [
    lambda d: d.update(policy_revision="0" * 64),
    lambda d: d.update(scanner_revision="scanner-v2"),
    lambda d: d.update(schema_version=True),
    lambda d: d.update(labels={}),
    lambda d: d["groups"].pop("g1"),
    lambda d: d["groups"].update(g1={"status": "rejected"}),
    lambda d: d["documents"].append({**d["documents"][0], "decisions": []}),
    lambda d: d["documents"][0]["decisions"][1].update(row_id="d1-c1"),
    lambda d: d["documents"][0]["decisions"][1].update(row_id=" "),
    lambda d: d["documents"][0]["decisions"][1].update(row_id="\ud800"),
    lambda d: d["documents"][0].update(document_id="\ud800"),
    lambda d: d["documents"][0]["provenance"].update(source="\ud800"),
    lambda d: d["groups"].update(g2={"status": "rejected", "reason": "\ud800"}),
    lambda d: d["groups"].update({"\ud800": {"status": "accepted"}}),
    lambda d: d["documents"][0]["provenance"].update(text="My birthday is May 12."),
])
def test_ambiguous_or_mismatched_bundle_exports_nothing(change):
    document = bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"]))
    change(document)
    with pytest.raises(ContractError) as error:
        export(document, POLICY, Budget())
    assert "birthday" not in str(error.value)


def test_unavailable_tokenizer_stops_the_export():
    with pytest.raises(RuntimeFailure):
        run(bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"])),
            Budget(failure=RuntimeFailure("unavailable")))


def cli(tmp_path, monkeypatch, document, runtime=None):
    monkeypatch.setattr(training_export, "LocalLayaRuntime", lambda *a, **k: runtime or Budget())
    source = tmp_path / "decisions.json"
    source.write_text(json.dumps(document), encoding="utf-8")
    return source, tmp_path / "out", [
        "--decisions", str(source), "--policy", str(POLICY_PATH), "--model", "m",
        "--assets", "a", "--output-dir", str(tmp_path / "out")]


def test_cli_publishes_both_files_once(tmp_path, monkeypatch, capsys):
    source, output, args = cli(tmp_path, monkeypatch,
                               bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"])))
    assert training_export.main(args) == 0
    assert "2 accepted, 0 rejected" in capsys.readouterr().out
    manifest = json.loads((output / "manifest.json").read_text())
    examples = (output / "examples.jsonl").read_bytes()
    assert manifest["examples_sha256"] == sha256(examples).hexdigest()
    assert manifest["decisions_sha256"] == sha256(source.read_bytes()).hexdigest()
    assert output.stat().st_mode & 0o077 == 0

    assert training_export.main(args) == 2
    assert (output / "examples.jsonl").read_bytes() == examples


@pytest.mark.parametrize("failure", [RuntimeFailure("private birthday"), None])
def test_cli_failure_is_sanitized_and_publishes_nothing(tmp_path, monkeypatch, capsys, failure):
    source, output, args = cli(tmp_path, monkeypatch,
                               bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"])),
                               Budget(failure=failure))
    if failure is None:
        source.write_text('{"text": "private birthday", "text": 1}')
    assert training_export.main(args) == 2
    assert "birthday" not in "".join(capsys.readouterr())
    assert not output.exists()


def test_cli_refuses_an_export_with_no_accepted_example(tmp_path, monkeypatch):
    document = bundle(make_document("d1", REPEATED, ["MASK", "MASK"]))
    _, output, args = cli(tmp_path, monkeypatch, document)
    assert training_export.main(args) == 2
    assert not output.exists()


def test_tracked_pilot_examples_export_completely_and_cover_every_label():
    source = Path(__file__).parents[1] / "data/training/pilot-decisions.json"
    _, manifest = export(json.loads(source.read_text(encoding="utf-8")), POLICY, Budget())
    counts = manifest["counts"]
    assert (counts["accepted"], counts["rejected"], counts["undecided_candidates"]) == (17, 0, 0)
    assert all(counts["by_action"].values()) and all(counts["by_category"].values())
