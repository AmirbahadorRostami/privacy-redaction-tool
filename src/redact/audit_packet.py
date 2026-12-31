"""Build a blind labeling page for scanner decisions and compare it with sealed proposals.

`build` rebuilds the selected source documents, refuses any overlap with the benchmark
inputs, and writes a packet and an offline HTML page. Neither holds a proposed action.
`compare` joins the saved labels with the proposals and prints counts.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from .batch import _read_input_rows
from .benchmark import NEMOTRON_LICENSE, NEMOTRON_REVISION, iter_nemotron
from .benchmark_validation import _fields, _load_json, _normalized, _publish, _version_one
from .contracts import ACTIONS, CATEGORIES, ContractError, _label, _require
from .policy import load_policy
from .scanner import SCANNER_REVISION, scan

NEAR_DUPLICATE = 0.8
PASS_MATCHES = 90
_SHINGLE = 4


def _shingles(text):
    text = _normalized(text)
    return {text[i:i + _SHINGLE] for i in range(len(text) - _SHINGLE + 1)}


def _similar(left, right):
    """Share of the smaller text's shingles found in the other, so an excerpt also matches."""
    smaller = min(len(left), len(right))
    return bool(smaller) and len(left & right) / smaller >= NEAR_DUPLICATE


def check_overlap(documents, benchmark):
    """Return IDs of documents that share a source, text or near-duplicate with the benchmark."""
    groups = {row["source_group_id"] for row in benchmark}
    digests = {row["source_text_sha256"] for row in benchmark if "source_text_sha256" in row}
    passages = {_normalized(text) for row in benchmark for text in
                (row["text"], row["text"].removeprefix(row["task_instruction"] + "\n\n"))}
    shingles = [_shingles(passage) for passage in passages]
    found = []
    for document in documents:
        own = _shingles(document["text"])
        if (document["group_id"] in groups or _digest(document["text"]) in digests
                or _normalized(document["text"]) in passages
                or any(_similar(own, other) for other in shingles)):
            found.append(document["document_id"])
    return found


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()


def _source_documents(selected, records):
    """Match the selected rows to pinned source records by row and text hash."""
    wanted = {row["source_row"]: row for row in selected}
    _require(len(wanted) == len(selected), "duplicate source row")
    documents = []
    for record in records:
        row = wanted.pop(record.provenance.source_row_index, None)
        if row is not None:
            _require(record.text_sha256 == row["text_sha256"], "source text hash")
            documents.append({
                "document_id": f"nemotron-train-{row['source_row']}",
                "group_id": record.provenance.source_group_id, "text": record.text,
                "candidate_ids": row["candidate_ids"],
                "provenance": {"source": record.provenance.repository,
                               "source_revision": NEMOTRON_REVISION, "source_split": "train",
                               "source_row": str(row["source_row"]), "license": NEMOTRON_LICENSE,
                               "transformation": "none"}})
        if not wanted:
            break
    _require(not wanted, "selected source rows")
    return documents


def _fictional_documents(selected):
    return [{**row, "group_id": f"l01:{row['document_id']}",
             "provenance": {"source": "written for the LH01 audit", "license": "project"}}
            for row in selected]


def build_packet(selection, records, benchmark, policy):
    """Return a packet of undecided scanner candidates. It never holds a proposed action."""
    _fields(selection, ("schema_version", "policy_id", "policy_revision", "scanner_revision",
                        "labeling_rule", "source", "fictional"), "selection fields")
    _version_one(selection)
    _require((selection["policy_id"], selection["policy_revision"])
             == (policy.policy_id, policy.revision), "selection policy")
    _require(selection["scanner_revision"] == SCANNER_REVISION, "selection scanner")
    _label(selection["labeling_rule"], "labeling rule")
    for row in selection["source"]:
        _fields(row, ("source_row", "text_sha256", "candidate_ids"), "source selection")
    for row in selection["fictional"]:
        _fields(row, ("document_id", "text", "candidate_ids"), "fictional selection")
    _require({row["split"] for row in benchmark} == {"dev", "test"}, "both benchmark splits")

    documents = _source_documents(selection["source"], records)
    documents += _fictional_documents(selection["fictional"])
    _require(len({d["document_id"] for d in documents}) == len(documents), "duplicate document")
    overlap = check_overlap(documents, benchmark)
    _require(not overlap, f"{len(overlap)} documents that overlap the benchmark")
    shingles = [_shingles(d["text"]) for d in documents]
    _require(len({d["group_id"] for d in documents}) == len(documents)
             and not any(_similar(a, b) for i, a in enumerate(shingles) for b in shingles[:i]),
             "independent documents")

    # A fixed order that does not follow the selection, with each document's decisions together.
    documents.sort(key=lambda d: _digest(d["document_id"]))
    decisions = 0
    for document in documents:
        candidates = {c.candidate_id: c for c in scan(document["text"])}
        chosen = document.pop("candidate_ids")
        _require(bool(chosen) and len(set(chosen)) == len(chosen) and set(chosen) <= set(candidates),
                 "selected scanner candidates")
        document["decisions"] = []
        for candidate in sorted((candidates[key] for key in chosen), key=lambda c: c.start):
            decisions += 1
            document["decisions"].append({
                "row_id": f"a{decisions:03}", "candidate_id": candidate.candidate_id,
                "start": candidate.start, "end": candidate.end, "category": candidate.category,
                "quote": document["text"][candidate.start:candidate.end]})
    return {"schema_version": 1, "policy_id": policy.policy_id, "policy_revision": policy.revision,
            "scanner_revision": SCANNER_REVISION, "labeling_rule": selection["labeling_rule"],
            "documents": documents}


def packet_bytes(packet):
    return (json.dumps(packet, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def _rows(packet):
    return {row["row_id"]: row for document in packet["documents"] for row in document["decisions"]}


def packet_report(packet):
    rows = _rows(packet).values()
    counts = Counter(row["category"] for row in rows)
    return {"documents": len(packet["documents"]), "decisions": len(rows),
            "by_category": {category: counts[category] for category in CATEGORIES},
            "packet_sha256": sha256(packet_bytes(packet)).hexdigest()}


def render_page(packet):
    """Return one offline HTML page. The packet is data, so no text can become markup."""
    template = Path(__file__).with_name("audit_page.html").read_text(encoding="utf-8")
    data = json.dumps({"packet_sha256": packet_report(packet)["packet_sha256"], **packet},
                      ensure_ascii=False)
    for char in "<>&\u2028\u2029":
        data = data.replace(char, f"\\u{ord(char):04x}")
    _require(template.count("__PACKET__") == 1, "page template")
    return template.replace("__PACKET__", data)


def _actions(document, kind, packet):
    """Return actions by row. Labels and proposals must cover the exact packet."""
    _fields(document, ("schema_version", "kind", "packet_sha256", "rows"), f"{kind} fields",
            ("elapsed_seconds", "saved_at", "author"))
    _version_one(document)
    _require(document["kind"] == kind, f"{kind} kind")
    _require(document["packet_sha256"] == packet_report(packet)["packet_sha256"], f"{kind} packet")
    actions = {}
    for row in document["rows"]:
        _fields(row, ("row_id", "action"), f"{kind} row", ("note",))
        _require(row["row_id"] not in actions, f"duplicate {kind} row")
        _require(row["action"] in ACTIONS, f"{kind} action")
        actions[row["row_id"]] = row["action"]
    _require(actions.keys() == _rows(packet).keys(), f"complete {kind}")
    return actions


def compare(packet, labels, proposals):
    """Compare one person's blind labels with the agent proposals, before any correction."""
    # Check the labels first, so an unfinished file never reaches the proposals.
    human = _actions(labels, "labels", packet)
    agent = _actions(proposals, "proposals", packet)
    rows = _rows(packet)
    source = {row["row_id"]: document["provenance"]["source"]
              for document in packet["documents"] for row in document["decisions"]}
    same = [key for key in rows if human[key] == agent[key]]

    def share(field):
        total = Counter(map(field, rows))
        matched = Counter(map(field, same))
        return {key: {"matched": matched[key], "total": total[key]} for key in sorted(total)}

    return {"decisions": len(rows), "matched": len(same),
            "passes": len(rows) == 100 and len(same) >= PASS_MATCHES,
            "by_human_action": share(lambda key: human[key]),
            "by_category": share(lambda key: rows[key]["category"]),
            "by_source": share(lambda key: source[key]),
            "elapsed_seconds": labels.get("elapsed_seconds"),
            "disagreements": [{"row_id": key, "human": human[key], "agent": agent[key]}
                              for key in rows if human[key] != agent[key]]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Write a blind packet and its labeling page.")
    build.add_argument("--selection", type=Path, required=True)
    build.add_argument("--source", type=Path, required=True, help="Pinned Nemotron train Parquet.")
    build.add_argument("--benchmark-inputs", type=Path, nargs="+", required=True,
                       help="Input-only development and test exports. No labels.")
    build.add_argument("--policy", type=Path, default=Path("config/privacy-policy-v1.0.json"))
    build.add_argument("--output-dir", type=Path, required=True, help="New local directory.")
    check = commands.add_parser("compare", help="Compare saved labels with the proposals.")
    for name in ("--packet", "--labels", "--proposals"):
        check.add_argument(name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "compare":
            packet, labels = _load_json(args.packet), _load_json(args.labels)
            _actions(labels, "labels", packet)
            result = compare(packet, labels, _load_json(args.proposals))
        else:
            _require(not args.output_dir.exists(), "output directory: already exists")
            benchmark = [row for path in args.benchmark_inputs
                         for row in _read_input_rows(path.read_bytes()).values()]
            packet = build_packet(_load_json(args.selection), iter_nemotron(args.source, "train"),
                                  benchmark, load_policy(args.policy))
            page = render_page(packet)
            args.output_dir.mkdir(parents=True, mode=0o700)
            _publish(args.output_dir / "packet.json", packet_bytes(packet).decode("utf-8"))
            _publish(args.output_dir / "label.html", page)
            result = packet_report(packet)
    except ContractError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, UnicodeError, ValueError, TypeError, KeyError, AttributeError):
        print("Could not read the audit inputs or write the packet", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
