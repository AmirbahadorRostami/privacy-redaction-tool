from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from redact import audit_packet
from redact.audit_packet import (build_packet, check_overlap, compare, packet_bytes, packet_report,
                                 render_page)
from redact.contracts import ContractError
from redact.policy import load_policy
from redact.scanner import SCANNER_REVISION, scan

ROOT = Path(__file__).resolve().parents[1]
POLICY = load_policy(ROOT / "config/privacy-policy-v1.0.json")
SOURCE = "Form for Belinda Okoro. Phone: 613-555-0147. The visit is on 2026-04-05."
REPEATED = "\U0001f600 Oona Varga wrote the book. Please call Oona Varga at home about the lease."


def digest(text):
    return sha256(text.encode()).hexdigest()


def record(row, text, group="nemotron:uid:1"):
    return SimpleNamespace(text=text, text_sha256=digest(text), provenance=SimpleNamespace(
        source_row_index=row, source_group_id=group, repository="nvidia/Nemotron-PII"))


def prompt(split, text="Summarize the garden plan for the spring season.", **changes):
    return {"prompt_id": f"p-{split}", "family_id": f"f-{split}", "source_group_id": f"g-{split}",
            "text": text, "task_instruction": "Summarize", "split": split, **changes}


BENCHMARK = [prompt("dev"), prompt("test", "List the tools needed to repair a wooden gate.")]


def selection(**changes):
    return {"schema_version": 1, "policy_id": POLICY.policy_id, "policy_revision": POLICY.revision,
            "scanner_revision": SCANNER_REVISION, "labeling_rule": "Redact private parts.",
            "source": [{"source_row": 7, "text_sha256": digest(SOURCE), "candidate_ids": ["c1", "c2"]}],
            "fictional": [{"document_id": "fict-01", "text": REPEATED,
                           "candidate_ids": [c.candidate_id for c in scan(REPEATED)]}], **changes}


def build(chosen=None, records=None, benchmark=BENCHMARK):
    return build_packet(chosen or selection(), records or [record(3, "Other"), record(7, SOURCE)],
                        benchmark, POLICY)


def answers(packet, kind, action="REDACT", **changes):
    rows = [{"row_id": row["row_id"], "action": action}
            for document in packet["documents"] for row in document["decisions"]]
    return {"schema_version": 1, "kind": kind, "rows": rows,
            "packet_sha256": packet_report(packet)["packet_sha256"], **changes}


def test_packet_holds_exact_candidates_and_no_action():
    packet = build()
    assert packet_report(packet)["decisions"] == 4
    for document in packet["documents"]:
        by_id = {c.candidate_id: c for c in scan(document["text"])}
        for row in document["decisions"]:
            candidate = by_id[row["candidate_id"]]
            assert (row["start"], row["end"], row["category"]) == (
                candidate.start, candidate.end, candidate.category)
            assert document["text"][row["start"]:row["end"]] == row["quote"]
            assert "action" not in row and "rule_id" not in row
    repeated = next(d for d in packet["documents"] if d["document_id"] == "fict-01")["decisions"]
    assert [row["quote"] for row in repeated] == ["Oona Varga"] * 2
    assert repeated[0]["start"] < repeated[1]["start"]
    assert packet_bytes(packet) == packet_bytes(build())


def test_missing_or_changed_source_is_refused():
    with pytest.raises(ContractError, match="source text hash"):
        build(records=[record(7, SOURCE + " ")])
    with pytest.raises(ContractError, match="selected source rows"):
        build(records=[record(3, "Other")])


@pytest.mark.parametrize("candidate_ids", [[], ["c1", "c1"], ["c99"]])
def test_selection_must_name_scanner_candidates(candidate_ids):
    chosen = selection()
    chosen["source"][0]["candidate_ids"] = candidate_ids
    with pytest.raises(ContractError, match="scanner candidates"):
        build(chosen)


@pytest.mark.parametrize("changes", [
    {"scanner_revision": "scanner-v1"}, {"policy_revision": "0" * 64}, {"labeling_rule": ""},
    {"proposals": []},
])
def test_stale_or_unexpected_selection_is_refused(changes):
    with pytest.raises(ContractError):
        build(selection(**changes))


@pytest.mark.parametrize("row", [
    prompt("test", source_group_id="nemotron:uid:1"),
    prompt("test", source_text_sha256=digest(SOURCE)),
    prompt("test", SOURCE),
    prompt("test", "Summarize\n\n" + SOURCE.upper()),
    prompt("test", SOURCE.replace("Belinda", "Melinda")),
    prompt("test", "Summarize\n\n" + SOURCE[:45]),
])
def test_benchmark_overlap_is_refused_without_naming_it(row):
    document = {"document_id": "d", "group_id": "nemotron:uid:1", "text": SOURCE}
    assert check_overlap([document], BENCHMARK) == []
    assert check_overlap([document], [row]) == ["d"]
    with pytest.raises(ContractError) as error:
        build(benchmark=[BENCHMARK[0], row])
    assert str(error.value) == "Invalid 1 documents that overlap the benchmark"


def test_both_benchmark_splits_are_required():
    with pytest.raises(ContractError, match="both benchmark splits"):
        build(benchmark=[BENCHMARK[0]])


def test_near_duplicate_audit_documents_are_refused():
    chosen = selection()
    chosen["fictional"].append({**chosen["fictional"][0], "document_id": "fict-02",
                                "text": REPEATED.replace("lease", "keys")})
    with pytest.raises(ContractError, match="independent documents"):
        build(chosen)


def test_page_embeds_text_as_data_only():
    chosen = selection()
    chosen["fictional"][0]["text"] = text = "</script><b>Oona Varga</b> wrote this. My name is Oona Varga."
    chosen["fictional"][0]["candidate_ids"] = [scan(text)[0].candidate_id]
    packet = build(chosen)
    page = render_page(packet)
    assert "</script><b>" not in page and page.count("</script>") == 2
    data = page.split('id="data">')[1].split("</script>")[0]
    assert json.loads(data) == {"packet_sha256": packet_report(packet)["packet_sha256"], **packet}
    assert "http" not in page.replace("http-equiv", "")
    assert "default-src 'none'" in page


def test_comparison_counts_matches_before_correction():
    packet = build()
    proposals = answers(packet, "proposals")
    proposals["rows"][0]["action"] = "KEEP"
    result = compare(packet, answers(packet, "labels", elapsed_seconds=60), proposals)
    assert (result["decisions"], result["matched"], result["passes"]) == (4, 3, False)
    assert result["by_human_action"] == {"REDACT": {"matched": 3, "total": 4}}
    assert result["by_source"] == {"nvidia/Nemotron-PII": {"matched": 1, "total": 2},
                                   "written for the LH01 audit": {"matched": 2, "total": 2}}
    assert result["disagreements"] == [{"row_id": "a001", "human": "REDACT", "agent": "KEEP"}]


@pytest.mark.parametrize("matched, passes", [(90, True), (89, False)])
def test_ninety_of_one_hundred_passes(monkeypatch, matched, passes):
    rows = {f"a{i:03}": {"category": "DOB"} for i in range(100)}
    monkeypatch.setattr(audit_packet, "_rows", lambda packet: rows)
    monkeypatch.setattr(audit_packet, "_actions", lambda document, kind, packet: document)
    human = dict.fromkeys(rows, "KEEP")
    agent = {key: "KEEP" if i < matched else "REVIEW" for i, key in enumerate(rows)}

    class Labels(dict):
        pass

    packet = {"documents": [{"provenance": {"source": "s"},
                             "decisions": [{"row_id": key} for key in rows]}]}
    result = compare(packet, Labels(human), agent)
    assert (result["matched"], result["passes"]) == (matched, passes)


@pytest.mark.parametrize("change", [
    lambda d: d["rows"].pop(), lambda d: d["rows"].append(d["rows"][0]),
    lambda d: d["rows"][0].update(action="MASK"), lambda d: d.update(packet_sha256="0" * 64),
    lambda d: d.update(kind="proposals"),
])
def test_incomplete_or_foreign_labels_stop_before_the_proposals_open(tmp_path, capsys, change):
    packet = build()
    labels = answers(packet, "labels")
    change(labels)
    (tmp_path / "packet.json").write_bytes(packet_bytes(packet))
    (tmp_path / "labels.json").write_text(json.dumps(labels))
    # The proposals do not exist, so an "Invalid benchmark JSON" error would mean they were opened.
    code = audit_packet.main(["compare", "--packet", str(tmp_path / "packet.json"), "--labels",
                              str(tmp_path / "labels.json"), "--proposals", str(tmp_path / "none")])
    assert code == 2 and "labels" in capsys.readouterr().err


def test_build_command_writes_once(tmp_path, monkeypatch, capsys):
    (tmp_path / "selection.json").write_text(json.dumps(selection()))
    (tmp_path / "inputs.jsonl").write_text("{}")
    monkeypatch.setattr(audit_packet, "iter_nemotron", lambda path, split: iter([record(7, SOURCE)]))
    monkeypatch.setattr(audit_packet, "_read_input_rows", lambda raw: {r["prompt_id"]: r for r in BENCHMARK})
    command = ["build", "--selection", str(tmp_path / "selection.json"), "--source", "x",
               "--benchmark-inputs", str(tmp_path / "inputs.jsonl"), "--policy",
               str(ROOT / "config/privacy-policy-v1.0.json"), "--output-dir", str(tmp_path / "out")]
    assert audit_packet.main(command) == 0
    report = json.loads(capsys.readouterr().out)
    assert sha256((tmp_path / "out/packet.json").read_bytes()).hexdigest() == report["packet_sha256"]
    assert sorted(p.name for p in (tmp_path / "out").iterdir()) == ["label.html", "packet.json"]
    assert audit_packet.main(command) == 2


def test_committed_selection_has_one_hundred_balanced_decisions():
    chosen = json.loads((ROOT / "data/training/audit-001.json").read_text())
    counts = {}
    for row in chosen["fictional"]:
        by_id = {c.candidate_id: c for c in scan(row["text"])}
        for key in row["candidate_ids"]:
            counts[by_id[key].category] = counts.get(by_id[key].category, 0) + 1
    assert counts == dict.fromkeys(("PERSON", "EMAIL", "PHONE", "HOME_ADDRESS", "DOB"), 8)
    assert sum(len(row["candidate_ids"]) for row in chosen["source"]) == 60
    # Source passages stay out of Git. Only their row, hash and candidate IDs are committed.
    assert all(set(row) == {"source_row", "text_sha256", "candidate_ids"} for row in chosen["source"])


def test_committed_selection_states_the_accepted_rule():
    chosen = json.loads((ROOT / "data/training/audit-001.json").read_text())
    assert "only part of a private detail" in chosen["labeling_rule"]
    assert "partly public and partly private, choose Review" in chosen["labeling_rule"]
