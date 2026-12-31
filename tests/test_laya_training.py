"""Fictional training-run behavior with a fake only at the Laya trainer boundary."""
from hashlib import sha256
import json
from pathlib import Path

import pytest

from redact import laya_runtime, laya_training
from redact.contracts import ContractError
from redact.detectors.laya import HEAD_MAX_LEN, LAYA_REVISION, MAX_LEN
from redact.laya_runtime import MODEL_REVISION, PACKAGE_VERSION, RuntimeFailure
from redact.laya_trained import TrainedLayaRuntime
from redact.laya_training import Recipe, train
from redact.scanner import SCANNER_REVISION
from redact.smoke_probe import file_hash
from redact.training_export import export
from test_laya_trained import make_checkpoint
from test_training_export import POLICY, REPEATED, Budget, bundle, make_document


class Trainer:
    """Writes the files the pinned trainer writes and reports a healthy run."""

    def __init__(self, **changes):
        self.changes, self.calls = changes, []

    def __call__(self, examples, model_dir, output_dir, recipe, device):
        self.calls.append((Path(examples).read_bytes(), recipe, device))
        if "error" in self.changes:
            raise self.changes["error"]
        make_checkpoint(Path(output_dir), self.changes.get("weights", "trained weights"))
        (Path(output_dir) / "tokenizer/tokenizer.json").write_text("resaved tokenizer")
        make_checkpoint(Path(output_dir) / "checkpoint_latest")
        (Path(output_dir) / "questions.json").write_text("{}")
        if "tamper" in self.changes:
            (Path(model_dir) / "README.md").write_text("changed")
        summary = {"train_items": 2, "calibration_items": 0, "skipped": {}, "epoch_loss": [1.0],
                   "optimizer_updates": 1, "planned_updates": 1, "devices": [device],
                   "finite_weights": True, "peak_device_bytes": 10, "versions": {"torch": "x"}}
        return {**summary, **{k: v for k, v in self.changes.items() if k in summary}}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    base = make_checkpoint(tmp_path / "base", "base weights")
    for name in ("config.json", "README.md"):
        (base / name).write_text("base " + name)
    names = [p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()]
    monkeypatch.setattr(laya_runtime, "PINNED_SHA256", {n: file_hash(base / n) for n in names})
    monkeypatch.setattr(laya_runtime.importlib.metadata, "version", lambda name: PACKAGE_VERSION)
    monkeypatch.delenv("PYTORCH_ENABLE_MPS_FALLBACK", raising=False)
    assets = tmp_path / "assets.json"
    assets.write_text(json.dumps({"schema_version": "1", "assets": [
        {"asset_id": n, "kind": "model", "revision": MODEL_REVISION, "filename": n, "license": "Apache-2.0",
         "source": f"https://huggingface.co/convaiinnovations/laya/resolve/{MODEL_REVISION}/{n}",
         "sha256": file_hash(base / n)} for n in names]}))
    data, manifest = export(bundle(make_document("d1", REPEATED, ["REDACT", "KEEP"])), POLICY, Budget())
    exported = tmp_path / "export"
    exported.mkdir()
    (exported / "examples.jsonl").write_bytes(data)
    (exported / "manifest.json").write_text(json.dumps(manifest))
    trainer = Trainer()
    monkeypatch.setattr(laya_training, "_finetune", lambda *a: trainer(*a))

    def use(**changes):
        trainer.changes = changes
    return (exported, base, assets, tmp_path / "run"), trainer, use


def test_run_publishes_a_verified_variant_and_leaves_the_base_unchanged(setup):
    paths, trainer, _ = setup
    exported, base, _, output = paths
    before = {p: p.read_bytes() for p in base.rglob("*") if p.is_file()}
    record = train(*paths, Recipe(seed=7, epochs=2), device="mps")

    assert before == {p: p.read_bytes() for p in base.rglob("*") if p.is_file()}
    data, recipe, device = trainer.calls[0]
    assert data == (exported / "examples.jsonl").read_bytes()
    assert (recipe.seed, recipe.epochs, device) == (7, 2, "mps")
    assert sorted(p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()) == [
        "checkpoint/encoder/config.json", "checkpoint/model.safetensors",
        "checkpoint/rl_agent_config.json", "checkpoint/tokenizer/tokenizer.json",
        "checkpoint/tokenizer/tokenizer_config.json", "inventory.json", "run.json"]
    # The base tokenizer is kept byte for byte, not the trainer's rewritten copy.
    assert ((output / "checkpoint/tokenizer/tokenizer.json").read_bytes()
            == (base / "tokenizer/tokenizer.json").read_bytes())
    assert json.loads((output / "run.json").read_text()) == record
    assert record["inventory_sha256"] == file_hash(output / "inventory.json")
    assert record["examples_sha256"] == sha256(data).hexdigest()
    assert record["optimizer_updates"] == 1 and record["calibration_items"] == 0
    assert record["device"] == "mps" and record["elapsed_seconds"] >= 0
    assert record["peak_process_bytes"] > 0
    runtime = TrainedLayaRuntime(output / "checkpoint", output / "inventory.json",
                                 record["inventory_sha256"])
    runtime._verify_assets()
    assert runtime.variant == "laya-ft-s7"
    assert "birthday" not in (output / "run.json").read_text()


@pytest.mark.parametrize("change", [
    {"train_items": 1}, {"calibration_items": 1}, {"skipped": {"invalid_target": 1}},
    {"optimizer_updates": 0, "planned_updates": 0}, {"optimizer_updates": 2}, {"devices": ["cpu"]},
    {"devices": ["cpu", "mps"]}, {"devices": []}, {"epoch_loss": [float("nan")]}, {"epoch_loss": []},
    {"finite_weights": False}, {"weights": "base weights"}, {"tamper": True},
    {"error": RuntimeError("private birthday")},
])
def test_unhealthy_run_publishes_nothing(setup, change):
    paths, _, use = setup
    use(**change)
    with pytest.raises((ContractError, RuntimeFailure)) as error:
        train(*paths, Recipe(seed=7), device="mps")
    assert "birthday" not in str(error.value)
    assert not paths[3].exists()
    assert not [p for p in paths[3].parent.iterdir() if p.name.startswith(".")]


def edit(path, **changes):
    path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))


@pytest.mark.parametrize("change", [
    {"policy_revision": "0" * 64}, {"scanner_revision": "scanner-v2"}, {"serializer_revision": "other"},
    {"tokenizer_revision": "0" * 40}, {"laya_version": "0.4.30"}, {"max_len": 512}, {"head_max_len": 64},
    {"examples_sha256": "0" * 64}, {"counts": {"accepted": 3}}, {"counts": {"accepted": 0}},
])
def test_stale_or_mismatched_export_never_starts_training(setup, change):
    paths, trainer, _ = setup
    edit(paths[0] / "manifest.json", **change)
    with pytest.raises(ContractError):
        train(*paths, Recipe(seed=7))
    assert trainer.calls == []


def test_changed_base_never_starts_training(setup):
    paths, trainer, _ = setup
    (paths[1] / "model.safetensors").write_text("changed")
    with pytest.raises(RuntimeFailure):
        train(*paths, Recipe(seed=7))
    assert trainer.calls == []


def test_silent_cpu_fallback_setting_and_existing_output_are_refused(setup, monkeypatch):
    paths, trainer, _ = setup
    monkeypatch.setenv("PYTORCH_ENABLE_MPS_FALLBACK", "1")
    with pytest.raises(ContractError):
        train(*paths, Recipe(seed=7), device="mps")
    monkeypatch.delenv("PYTORCH_ENABLE_MPS_FALLBACK")
    paths[3].mkdir()
    with pytest.raises(ContractError):
        train(*paths, Recipe(seed=7))
    assert trainer.calls == []


@pytest.mark.parametrize("values", [
    {"seed": -1}, {"seed": True}, {"seed": 2**32}, {"seed": 1, "epochs": 0},
    {"seed": 1, "micro_batch": 1.0}, {"seed": 1, "grad_accum": 0}, {"seed": 1, "freeze_encoder": 1}])
def test_invalid_recipe_is_rejected(values):
    with pytest.raises(ContractError):
        Recipe(**values)


def test_cli_trains_and_sanitizes_failures(setup, capsys):
    paths, trainer, use = setup
    names = ("--export-dir", "--model", "--assets", "--output-dir")
    args = [x for pair in zip(names, map(str, paths)) for x in pair] + ["--seed", "7", "--device", "cpu"]
    use(error=RuntimeError("private birthday"))
    assert laya_training.main(args) == 2
    message = "".join(capsys.readouterr())
    assert "RuntimeError" in message and "birthday" not in message and not paths[3].exists()
    use()
    assert laya_training.main(args) == 0
    output = capsys.readouterr().out
    assert "laya-ft-s7" in output and file_hash(paths[3] / "inventory.json") in output
    assert trainer.calls[-1][2] == "cpu"


def test_pins_used_by_the_manifest_match_this_checkout(setup):
    manifest = json.loads((setup[0][0] / "manifest.json").read_text())
    assert (manifest["scanner_revision"], manifest["serializer_revision"]) == (SCANNER_REVISION, LAYA_REVISION)
    assert (manifest["max_len"], manifest["head_max_len"]) == (MAX_LEN, HEAD_MAX_LEN)
