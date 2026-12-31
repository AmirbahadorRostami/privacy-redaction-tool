"""Fictional trained-checkpoint identity, verification and preview behavior."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from redact import laya_runtime, laya_trained
from redact.contracts import ContractError, DetectorConfig
from redact.detectors.laya import LAYA_REVISION, detect, detect_variant
from redact.laya_runtime import RuntimeFailure
from redact.laya_trained import TrainedLayaRuntime, analyze, write_inventory
from redact.policy import load_policy
from redact.smoke_probe import file_hash

POLICY = load_policy(Path(__file__).parents[1] / "config/privacy-policy-v1.0.json")
TEXT = "Born May 12. Due May 12."
SHARED = ("encoder/config.json", "tokenizer/tokenizer.json", "tokenizer/tokenizer_config.json")
EXAMPLES = "e" * 64


class Agent:
    """SDK boundary double: answers from a script and reports its device."""

    cpu_fallback_count = 0

    def __init__(self, *actions, device="mps"):
        self.actions, self.device = list(actions), device

    @staticmethod
    def _to_internal(question):
        return question

    def _encode_state(self, *args, **limits):
        return [{"ids": [1, 2], "markers": [1, 2, 3], "options": {"options": 3, "options_distinct": 3},
                 "state_stats": {"truncated": False, "state_tokens_dropped": 0}}]

    def predict(self, *args, **limits):
        action = self.actions.pop(0)
        if action == "FALLBACK":
            self.cpu_fallback_count += 1
            action = "KEEP"
        return {"answers": {"action": {"type": "choice", "choice": action}},
                "usage": {"input_tokens": 2, "state_tokens": 1, "output_tokens": 0, "truncated": False,
                          "state_tokens_dropped": 0, "truncated_questions": []}}


def make_checkpoint(root, weights="trained weights"):
    for name in SHARED:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("base " + name)
    (root / "model.safetensors").write_text(weights)
    (root / "rl_agent_config.json").write_text("{}")
    return root


@pytest.fixture
def sdk(tmp_path, monkeypatch):
    base = make_checkpoint(tmp_path / "base", "base weights")
    monkeypatch.setattr(laya_runtime, "PINNED_SHA256", {
        name: file_hash(base / name) for name in (*SHARED, "model.safetensors", "rl_agent_config.json")})
    state = SimpleNamespace(agent=Agent("REDACT", "KEEP"), loads=[])

    def load(path, **options):
        state.loads.append((path, options))
        return state.agent
    monkeypatch.setattr(laya_runtime.importlib.metadata, "version", lambda name: "0.4.31")
    monkeypatch.setattr(laya_runtime.importlib, "import_module", lambda name: SimpleNamespace(load=load))
    return state


def trained(tmp_path, seed=7, weights="trained weights"):
    run = tmp_path / f"run-{seed}"
    checkpoint = make_checkpoint(run / "checkpoint", weights)
    digest = write_inventory(checkpoint, run / "inventory.json", seed=seed, examples_sha256=EXAMPLES)
    return checkpoint, run / "inventory.json", digest


def test_trained_checkpoint_previews_under_its_own_identity(tmp_path, sdk):
    checkpoint, inventory, digest = trained(tmp_path)
    runtime = TrainedLayaRuntime(checkpoint, inventory, digest)
    detection, preview = analyze(TEXT, POLICY, runtime, input_revision="i1")

    assert sdk.loads == [(str(checkpoint.resolve()), {"device": "mps", "backend": "eager"})]
    assert detection.status == "COMPLETE" and preview.status == "READY"
    assert [f.action for f in detection.findings] == ["REDACT", "KEEP"]
    assert "Born May 12" not in preview.rendered_text and "Due May 12." in preview.rendered_text
    assert detection.detector_id == detection.config.config_id == "laya-ft-s7"
    assert digest in detection.config.revision
    assert all("laya-base" not in f.origin and "laya-ft-s7" in f.origin for f in detection.findings)


def test_trained_runtime_cannot_be_reported_as_base(tmp_path, sdk):
    runtime = TrainedLayaRuntime(*trained(tmp_path))
    config = DetectorConfig("laya-base", LAYA_REVISION, POLICY.policy_id, POLICY.revision)
    result = detect(TEXT, POLICY, config, input_revision="i1", runtime=runtime)
    assert (result.status, result.error_code) == ("ERROR", "UNSUPPORTED_CONFIGURATION")
    assert sdk.loads == []


def test_runtime_cannot_be_reported_under_another_inventory(tmp_path, sdk):
    runtime = TrainedLayaRuntime(*trained(tmp_path))
    other = "laya-ft-s7-" + "0" * 64
    config = DetectorConfig("laya-ft-s7", other, POLICY.policy_id, POLICY.revision)
    result = detect_variant(TEXT, POLICY, config, input_revision="i1", runtime=runtime,
                            detector_id="laya-ft-s7", revision=other)
    assert result.error_code == "UNSUPPORTED_CONFIGURATION" and sdk.loads == []


def test_base_runtime_cannot_be_reported_as_trained():
    with pytest.raises(ContractError):
        analyze(TEXT, POLICY, laya_runtime.LocalLayaRuntime("m", "a"), input_revision="i1")


@pytest.mark.parametrize("change", ["weights", "config", "tokenizer", "extra", "missing", "symlink"])
def test_changed_files_never_reach_the_sdk(tmp_path, sdk, change):
    checkpoint, inventory, digest = trained(tmp_path)
    if change == "extra":
        (checkpoint / "notes.txt").write_text("private birthday")
    elif change == "missing":
        (checkpoint / "encoder/config.json").unlink()
    elif change == "symlink":
        original = checkpoint / "model.safetensors"
        original.rename(tmp_path / "moved")
        original.symlink_to(tmp_path / "moved")
    else:
        name = {"weights": "model.safetensors", "config": "rl_agent_config.json",
                "tokenizer": "tokenizer/tokenizer.json"}[change]
        (checkpoint / name).write_text("changed")
    detection, preview = analyze(TEXT, POLICY, TrainedLayaRuntime(checkpoint, inventory, digest),
                                 input_revision="i1")
    assert detection.error_code == "RUNTIME_UNAVAILABLE" and not detection.findings
    assert preview.status == "ERROR" and not preview.rendered_text
    assert sdk.loads == []


def test_exchanged_seeds_are_rejected(tmp_path, sdk):
    first, first_inventory, first_digest = trained(tmp_path, 1, "one")
    second, second_inventory, _ = trained(tmp_path, 2, "two")
    with pytest.raises(ContractError):
        TrainedLayaRuntime(second, second_inventory, first_digest)
    runtime = TrainedLayaRuntime(second, first_inventory, first_digest)
    detection, _ = analyze(TEXT, POLICY, runtime, input_revision="i1")
    assert detection.error_code == "RUNTIME_UNAVAILABLE" and sdk.loads == []


def test_inventory_rewritten_after_construction_is_rejected(tmp_path, sdk):
    checkpoint, inventory, digest = trained(tmp_path)
    runtime = TrainedLayaRuntime(checkpoint, inventory, digest)
    (checkpoint / "model.safetensors").write_text("other")
    write_inventory(checkpoint, inventory, seed=7, examples_sha256=EXAMPLES)
    detection, _ = analyze(TEXT, POLICY, runtime, input_revision="i1")
    assert detection.error_code == "RUNTIME_UNAVAILABLE" and sdk.loads == []


@pytest.mark.parametrize("change", ["base-weights", "tokenizer", "extra"])
def test_inventory_refuses_a_checkpoint_that_is_not_a_trained_variant(tmp_path, sdk, change):
    checkpoint = make_checkpoint(tmp_path / "c", "base weights" if change == "base-weights" else "new")
    if change == "tokenizer":
        (checkpoint / "tokenizer/tokenizer.json").write_text("other tokenizer")
    if change == "extra":
        (checkpoint / "train_report.json").write_text("{}")
    with pytest.raises(ContractError):
        write_inventory(checkpoint, tmp_path / "inventory.json", seed=1, examples_sha256=EXAMPLES)
    assert not (tmp_path / "inventory.json").exists()


@pytest.mark.parametrize("change", [
    {"variant": "laya-base"}, {"variant": "laya-ft-s07"}, {"variant": "laya-ft-s8"}, {"seed": True},
    {"base_revision": "0" * 40}, {"laya_version": "0.4.30"}, {"note": "x"}, {"files": {}},
])
def test_malformed_inventory_is_rejected_at_construction(tmp_path, sdk, change):
    checkpoint, inventory, _ = trained(tmp_path)
    inventory.write_text(json.dumps({**json.loads(inventory.read_text()), **change}))
    with pytest.raises(ContractError):
        TrainedLayaRuntime(checkpoint, inventory, file_hash(inventory))


@pytest.mark.parametrize(("actions", "code"), [
    (("REDACT", "MASK"), "INVALID_RESPONSE"), (("REDACT", "FALLBACK"), "RUNTIME_UNAVAILABLE")])
def test_invalid_choice_or_device_fallback_leaves_no_partial_findings(tmp_path, sdk, actions, code):
    sdk.agent = Agent(*actions)
    detection, preview = analyze(TEXT, POLICY, TrainedLayaRuntime(*trained(tmp_path)),
                                 input_revision="i1")
    assert detection.detector_id == "laya-ft-s7"
    assert detection.error_code == code and not detection.findings and not preview.rendered_text


def test_empty_scan_keeps_text_without_loading_the_model(tmp_path, sdk):
    text = "Summarize the meeting notes."
    detection, preview = analyze(text, POLICY, TrainedLayaRuntime(*trained(tmp_path)),
                                 input_revision="i1")
    assert detection.status == "COMPLETE" and preview.rendered_text == text and sdk.loads == []


def test_review_blocks_a_ready_preview(tmp_path, sdk):
    sdk.agent = Agent("REVIEW", "KEEP")
    _, preview = analyze(TEXT, POLICY, TrainedLayaRuntime(*trained(tmp_path)), input_revision="i1")
    assert preview.status == "REVIEW_REQUIRED"


def cli(tmp_path):
    checkpoint, _, digest = trained(tmp_path)
    (checkpoint.parent / "run.json").write_text(json.dumps({"inventory_sha256": digest}))
    return ["--run-dir", str(checkpoint.parent), "--inventory-sha256", digest]


def test_reload_check_reports_counts_without_text(tmp_path, sdk, capsys):
    sdk.agent = Agent(*["REDACT"] * 50)
    assert laya_trained.main(cli(tmp_path)) == 0
    output = capsys.readouterr().out
    report = json.loads(output)
    assert report["variant"] == "laya-ft-s7" and report["device"] == "mps"
    assert report["decisions"]["REDACT"] >= 2 and report["empty_scan_previews"] >= 1
    assert "May" not in output


def test_reload_check_rejects_another_runs_record(tmp_path, sdk, capsys):
    args = cli(tmp_path)
    (tmp_path / "run-7/run.json").write_text(json.dumps({"inventory_sha256": "0" * 64}))
    assert laya_trained.main(args) == 2
    assert "run record" in capsys.readouterr().err and sdk.loads == []


def test_reload_check_fails_on_any_failed_attempt(tmp_path, sdk, capsys):
    sdk.agent = Agent("REDACT", "private birthday")
    assert laya_trained.main(cli(tmp_path)) == 2
    captured = capsys.readouterr()
    assert captured.out == "" and "INVALID_RESPONSE" in captured.err and "birthday" not in captured.err


def test_loading_errors_are_sanitized(tmp_path, sdk, monkeypatch):
    def broken(name):
        raise OSError("private birthday")
    monkeypatch.setattr(laya_runtime.importlib, "import_module", broken)
    with pytest.raises(RuntimeFailure) as error:
        TrainedLayaRuntime(*trained(tmp_path))._load()
    assert "birthday" not in str(error.value)
