"""Batch and archive tests with fictional input-only benchmark exports."""
from hashlib import sha256
import json
from pathlib import Path

from redact.cli import main

ROOT = Path(__file__).parents[1]
POLICY = ROOT / "config/privacy-policy-v1.0.json"


def write_json(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return path


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def records(run_dir):
    return [json.loads(line) for line in (run_dir / "attempts.jsonl").read_text().splitlines()]


def request(tmp_path, *, split="dev", rows=None, detectors=None):
    config = write_json(tmp_path / "config.json", {
        "schema_version": 1,
        "policy": str(POLICY),
        "power_settings": "fixture",
        "attempt_timeout_seconds": 5,
        "load_timeout_seconds": 10,
        "detectors": detectors if detectors is not None else [{"id": "rules"}],
    })
    prompt = {
        "prompt_id": "fiction-01", "family_id": "family-01", "source_group_id": "source-01",
        "stratum": "sensitive", "split": split, "policy_id": "privacy-policy-v1.0",
        "policy_revision": sha256(POLICY.read_bytes()).hexdigest(),
        "task_instruction": "Summarize this.",
        "text": "Summarize this. My personal email is maya@example.invalid. Deadline June 3.",
    }
    inputs = tmp_path / "inputs.jsonl"
    inputs.write_text("".join(json.dumps({**prompt, **row}) + "\n" for row in (rows or [{}])),
                      encoding="utf-8")
    run_dir = tmp_path / "runs" / "fixture"
    args = ["--split", split, "--config", str(config), "--inputs", str(inputs),
            "--run-dir", str(run_dir)]
    return args, run_dir


def test_evaluate_archives_automatic_previews_and_errors(tmp_path, capsys):
    args, run_dir = request(tmp_path, rows=[
        {}, {"prompt_id": "fiction-02", "text": "x" * 1201},
    ])
    assert main(["evaluate", *args]) == 0
    output = capsys.readouterr()
    assert "maya@example.invalid" not in output.out + output.err
    manifest = read_json(run_dir / "manifest.json")
    assert (manifest["status"], manifest["expected_attempts"], manifest["attempt_count"]) == (
        "COMPLETE", 2, 2,
    )
    assert manifest["attempts_sha256"] == sha256((run_dir / "attempts.jsonl").read_bytes()).hexdigest()
    good, error = records(run_dir)
    assert good["preview"]["status"] == "READY"
    assert "maya@example.invalid" not in good["preview"]["rendered_text"]
    assert "Deadline June 3" in good["preview"]["rendered_text"]
    assert len(good["preview"]["removed_positions"]) == len("maya@example.invalid")
    assert error["detection"]["error_code"] == "INPUT_TOO_LONG"
    assert error["preview"] is None
    assert main(["archive", "--run-dir", str(run_dir)]) == 0
    assert main(["evaluate", *args]) == 2
    assert len(records(run_dir)) == 2


def test_evaluate_rejects_duplicates_and_annotation_fields_before_writing(tmp_path):
    args, run_dir = request(tmp_path, rows=[{}, {}])
    assert main(["evaluate", *args]) == 2
    assert not run_dir.exists()
    args, run_dir = request(tmp_path, rows=[{"spans": []}])
    assert main(["evaluate", *args]) == 2
    assert not run_dir.exists()


def test_timing_uses_fixed_subset_and_three_warm_repetitions(tmp_path):
    args, run_dir = request(tmp_path, rows=[{}, {"prompt_id": "fiction-02"}])
    subset = write_json(tmp_path / "subset.json", {"schema_version": 1, "prompt_ids": ["fiction-02"]})
    assert main(["timing", *args, "--subset", str(subset)]) == 0
    manifest = read_json(run_dir / "manifest.json")
    assert manifest["mode"] == "timing"
    assert manifest["initial_loads"][0]["wall_ms"] >= 0
    assert manifest["warmups"][0]["status"] in ("READY", "REVIEW_REQUIRED")
    assert manifest["display_context_included"] is False
    attempts = records(run_dir)
    assert [(r["prompt_id"], r["repetition"]) for r in attempts] == [
        ("fiction-02", 1), ("fiction-02", 2), ("fiction-02", 3),
    ]
    assert all(r["wall_ms"] >= 0 and "preview" not in r for r in attempts)
    assert main(["archive", "--run-dir", str(run_dir)]) == 0
    with (run_dir / "attempts.jsonl").open("a", encoding="utf-8") as stream:
        stream.write("{}\n")
    assert main(["archive", "--run-dir", str(run_dir)]) == 2
