"""Train, save and reload a tiny random model through the real pinned Laya SDK on CPU.

Needs the optional laya extra. This proves the SDK integration, not model quality or
that the full checkpoint fits on the study Mac.
"""
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

pytest.importorskip("laya", reason="optional laya extra is not installed")

from redact import laya_runtime
from redact.laya_runtime import MODEL_REVISION, LocalLayaRuntime
from redact.laya_trained import TrainedLayaRuntime, analyze
from redact.laya_training import Recipe, train
from redact.smoke_probe import file_hash
from redact.training_export import export
from test_training_export import POLICY, REPEATED, bundle, make_document

ROOT = Path(__file__).parents[1]
RELOAD = """
import json, sys
from redact import laya_runtime, laya_trained
laya_runtime.PINNED_SHA256 = json.loads(sys.argv[1])
raise SystemExit(laya_trained.main(sys.argv[2:]))
"""


@pytest.fixture(scope="module")
def tiny_base(tmp_path_factory):
    import torch
    from laya.common import build_model
    from laya.train import save_checkpoint
    from tokenizers import Tokenizer, models, pre_tokenizers, trainers
    from transformers import ModernBertConfig, PreTrainedTokenizerFast

    root = tmp_path_factory.mktemp("tiny") / "base"
    special = {"unk_token": "[UNK]", "cls_token": "[CLS]", "sep_token": "[SEP]",
               "pad_token": "[PAD]", "mask_token": "[MASK]"}
    words = Tokenizer(models.WordLevel(unk_token="[UNK]"))
    words.pre_tokenizer = pre_tokenizers.BertPreTokenizer()
    words.train_from_iterator(
        [(ROOT / "config/privacy-policy-v1.0.json").read_text(encoding="utf-8"), REPEATED,
         "action choice question state candidate marked_text REDACT KEEP REVIEW"],
        trainers.WordLevelTrainer(special_tokens=list(special.values())))
    tokenizer = PreTrainedTokenizerFast(tokenizer_object=words, **special)
    encoder = ModernBertConfig(
        vocab_size=len(tokenizer), hidden_size=64, intermediate_size=64, num_hidden_layers=2,
        num_attention_heads=2, max_position_embeddings=8192, pad_token_id=tokenizer.pad_token_id,
        cls_token_id=tokenizer.cls_token_id, sep_token_id=tokenizer.sep_token_id,
        bos_token_id=tokenizer.cls_token_id, eos_token_id=tokenizer.sep_token_id)
    encoder.save_pretrained(root / "encoder")
    config = {"encoder": "tiny", "head_layers": 2, "max_len": 512, "head_max_len": 192,
              "act_costs": {"escalate": 0.5}, "temperature": [1.0, 1.0, 1.0]}
    torch.manual_seed(0)
    model = build_model(config, encoder_dir=str(root / "encoder"))
    for name, value in model.named_parameters():
        torch.nn.init.normal_(value, std=0.02) if value.dim() > 1 else torch.nn.init.constant_(
            value, 0.0 if name.endswith("bias") else 1.0)
    model.temperature.fill_(1.0)
    save_checkpoint(model, tokenizer, config, str(root))
    # Match the pinned layout: exactly two tokenizer files, plus config and README.
    for path in (root / "tokenizer").iterdir():
        if path.name not in ("tokenizer.json", "tokenizer_config.json"):
            path.unlink()
    settings = root / "tokenizer/tokenizer_config.json"
    settings.write_text(json.dumps({**json.loads(settings.read_text()),
                                    "tokenizer_class": "PreTrainedTokenizerFast"}))
    (root / "config.json").write_text("{}")
    (root / "README.md").write_text("Tiny random fixture")
    return root


def test_real_trainer_output_reloads_offline_in_a_fresh_process(tiny_base, tmp_path, monkeypatch):
    names = [p.relative_to(tiny_base).as_posix() for p in tiny_base.rglob("*") if p.is_file()]
    pins = {name: file_hash(tiny_base / name) for name in names}
    monkeypatch.setattr(laya_runtime, "PINNED_SHA256", pins)
    assets = tmp_path / "assets.json"
    assets.write_text(json.dumps({"schema_version": "1", "assets": [
        {"asset_id": n, "kind": "model", "revision": MODEL_REVISION, "filename": n, "license": "Apache-2.0",
         "source": f"https://huggingface.co/convaiinnovations/laya/resolve/{MODEL_REVISION}/{n}",
         "sha256": pins[n]} for n in names]}))
    texts = {"d1": REPEATED, "d2": "Born June 3. Due June 3.", "d3": "My birthday is May 5."}
    documents = [make_document(name, text, ["REDACT", "KEEP"][:text.count("May") + text.count("June")])
                 for name, text in texts.items()]
    data, manifest = export(bundle(*documents), POLICY, LocalLayaRuntime(tiny_base, assets, device="cpu"))
    exported = tmp_path / "export"
    exported.mkdir()
    (exported / "examples.jsonl").write_bytes(data)
    (exported / "manifest.json").write_text(json.dumps(manifest))

    run = tmp_path / "run"
    record = train(exported, tiny_base, assets, run, Recipe(seed=3, epochs=2, micro_batch=2, grad_accum=2), device="cpu")
    assert (record["train_items"], record["calibration_items"], record["skipped"]) == (5, 0, {})
    assert record["optimizer_updates"] == 4 and len(record["epoch_loss"]) == 2
    settings = json.loads((run / "checkpoint/rl_agent_config.json").read_text())
    # The trainer truncates long rows without counting them as skipped, so its limits matter.
    assert (settings["max_len"], settings["head_max_len"]) == (4096, 192)
    used = settings["training"]["laya_train"]
    assert {name: used[name] for name in ("loss", "calib_frac", "gradient_checkpointing", "seed", "epochs",
                                          "micro_batch", "grad_accum", "freeze_encoder")} == {
        "loss": "soft-ce", "calib_frac": 0.0, "gradient_checkpointing": True, "seed": 3, "epochs": 2,
        "micro_batch": 2, "grad_accum": 2, "freeze_encoder": False}
    assert {name: file_hash(tiny_base / name) for name in names} == pins

    runtime = TrainedLayaRuntime(run / "checkpoint", run / "inventory.json",
                                 record["inventory_sha256"], device="cpu")
    detection, preview = analyze(REPEATED, POLICY, runtime, input_revision="i1")
    assert detection.status == "COMPLETE" and len(detection.findings) == 2
    assert preview.status in ("READY", "REVIEW_REQUIRED")

    result = subprocess.run(
        [sys.executable, "-c", RELOAD, json.dumps(pins), "--run-dir", str(run), "--device", "cpu",
         "--inventory-sha256", record["inventory_sha256"],
         "--policy", str(ROOT / "config/privacy-policy-v1.0.json")],
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")}, capture_output=True, text=True, timeout=300)
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["variant"] == "laya-ft-s3" and sum(report["decisions"].values()) >= 4
    assert report["empty_scan_previews"] == 1
