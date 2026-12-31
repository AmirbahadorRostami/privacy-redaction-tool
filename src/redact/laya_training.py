"""Train one local Laya checkpoint from exported examples.

The pinned trainer does the optimization. This module checks its inputs, compares what
it reports with the export, and publishes a run only when every check passes. The base
checkpoint is read, never written.
"""
import argparse
from dataclasses import asdict, dataclass
import importlib.metadata
import json
import math
import os
from pathlib import Path
import platform
import resource
import shutil
import sys
from tempfile import TemporaryDirectory
from time import perf_counter
import warnings

from .contracts import ContractError, _hash, _require
from .detectors.laya import _POLICY_REVISION, HEAD_MAX_LEN, LAYA_REVISION, MAX_LEN
from .laya_runtime import (MODEL_REVISION, PACKAGE_VERSION, LocalLayaRuntime, RuntimeFailure,
                           quiet_runtime)
from .laya_trained import SHARED_FILES, TRAINED_FILES, variant_id, write_inventory
from .scanner import SCANNER_REVISION
from .smoke import read_json
from .smoke_probe import file_hash

EXPORT_PINS = {"schema_version": 1, "policy_revision": _POLICY_REVISION,
               "scanner_revision": SCANNER_REVISION, "serializer_revision": LAYA_REVISION,
               "tokenizer_revision": MODEL_REVISION, "laya_version": PACKAGE_VERSION,
               "max_len": MAX_LEN, "head_max_len": HEAD_MAX_LEN}


@dataclass(frozen=True)
class Recipe:
    """Settings a run may vary. Learning rates stay at the pinned trainer's defaults."""

    seed: int
    epochs: int = 1
    micro_batch: int = 1
    grad_accum: int = 8
    freeze_encoder: bool = False

    def __post_init__(self):
        _require(type(self.seed) is int and 0 <= self.seed < 2**32, "seed")
        for name in ("epochs", "micro_batch", "grad_accum"):
            _require(type(getattr(self, name)) is int and getattr(self, name) > 0, name)
        _require(type(self.freeze_encoder) is bool, "freeze_encoder")


def _finetune(examples, model_dir, output_dir, recipe, device):
    """Run the pinned trainer and measure what its own summary does not report."""
    import torch
    from torch.optim.optimizer import register_optimizer_step_post_hook
    from laya import train as sdk

    seen = {"updates": 0, "devices": set(), "bytes": 0}

    def after_step(optimizer, args, kwargs):
        seen["updates"] += 1
        seen["devices"].update(p.device.type for group in optimizer.param_groups for p in group["params"])
        if device == "mps":
            seen["bytes"] = max(seen["bytes"], torch.mps.driver_allocated_memory())

    config = sdk.TrainConfig(loss="soft-ce", calib_frac=0.0, max_len=MAX_LEN, head_max_len=HEAD_MAX_LEN,
                             gradient_checkpointing=True, **asdict(recipe))
    hook = register_optimizer_step_post_hook(after_step)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            summary = sdk.finetune(str(examples), str(model_dir), str(output_dir), config, device=device)
    finally:
        hook.remove()

    from safetensors.torch import load_file
    weights = load_file(str(Path(output_dir) / "model.safetensors"))
    return {
        **{name: summary[name] for name in ("train_items", "calibration_items", "skipped", "epoch_loss")},
        "optimizer_updates": seen["updates"],
        "planned_updates": sdk.optimizer_updates(summary["train_items"], recipe.micro_batch,
                                                 recipe.grad_accum, recipe.epochs),
        "devices": sorted(seen["devices"]), "peak_device_bytes": seen["bytes"],
        "finite_weights": all(bool(torch.isfinite(value).all()) for value in weights.values()),
        "versions": {name: importlib.metadata.version(name) for name in ("torch", "transformers")},
    }


def _read_export(directory):
    """Return the example path, digest and count after checking them against the manifest."""
    examples = Path(directory) / "examples.jsonl"
    manifest = read_json(Path(directory) / "manifest.json")
    _require(type(manifest) is dict, "export manifest")
    for name, value in EXPORT_PINS.items():
        _require(type(manifest.get(name)) is type(value) and manifest[name] == value, f"export {name}")
    digest = manifest.get("examples_sha256")
    _hash(digest, "export hash")
    _require(file_hash(examples) == digest, "changed export")
    counts = manifest.get("counts")
    with examples.open("rb") as lines:
        total = sum(1 for _ in lines)
    _require(type(counts) is dict and type(counts.get("accepted")) is int
             and counts["accepted"] == total > 0, "export count")
    return examples, digest, total


def _check_summary(summary, total, device):
    _require(summary["train_items"] == total and not summary["skipped"], "trained item count")
    _require(summary["calibration_items"] == 0, "calibration items")
    _require(summary["optimizer_updates"] == summary["planned_updates"] > 0, "optimizer updates")
    _require(summary["devices"] == [device], "training device")
    losses = summary["epoch_loss"]
    _require(bool(losses) and all(math.isfinite(loss) for loss in losses), "training loss")
    _require(summary["finite_weights"] is True, "trained weights")


def _peak_process_bytes():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def train(export_dir, model_dir, assets_path, output_dir, recipe, *, device="mps"):
    """Train, verify and publish one run. A failed run leaves no output directory."""
    _require(type(recipe) is Recipe, "recipe")
    output = Path(output_dir)
    _require(not output.exists(), "output directory: already exists")
    # With this set, PyTorch moves unsupported operations to the CPU without an error.
    _require(device != "mps" or os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK", "0") == "0",
             "PYTORCH_ENABLE_MPS_FALLBACK setting")
    base = LocalLayaRuntime(model_dir, assets_path, device=device)
    examples, digest, total = _read_export(export_dir)
    output.parent.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix=".laya-training-", dir=output.parent) as staging:
        raw, run = Path(staging) / "raw", Path(staging) / "run"
        run.mkdir(mode=0o700)
        started = perf_counter()
        try:
            base._verify_assets()
            _require(importlib.metadata.version("laya") == PACKAGE_VERSION, "Laya package pin")
            for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_TELEMETRY"):
                os.environ[key] = "1"
            with quiet_runtime():
                summary = _finetune(examples, model_dir, raw, recipe, device)
            base._verify_assets()
        except Exception as error:
            # SDK messages can quote training rows, so name only the exception type.
            raise RuntimeFailure(f"Local Laya training failed: {type(error).__name__}") from None
        elapsed = perf_counter() - started
        _check_summary(summary, total, device)
        _require(file_hash(examples) == digest, "changed export")

        checkpoint = run / "checkpoint"
        for source, names in ((raw, TRAINED_FILES), (Path(model_dir), SHARED_FILES)):
            for name in names:
                (checkpoint / name).parent.mkdir(parents=True, exist_ok=True)
                # The trainer's rewritten tokenizer is dropped in favor of the base bytes.
                (shutil.move if source is raw else shutil.copyfile)(source / name, checkpoint / name)
        inventory_sha256 = write_inventory(checkpoint, run / "inventory.json", seed=recipe.seed,
                                           examples_sha256=digest)
        record = {
            "schema_version": 1, "variant": variant_id(recipe.seed), "inventory_sha256": inventory_sha256,
            "examples_sha256": digest, "base_revision": MODEL_REVISION, "laya_version": PACKAGE_VERSION,
            "recipe": asdict(recipe), "device": device, "platform": platform.platform(),
            "python": platform.python_version(), "versions": summary["versions"],
            **{name: summary[name] for name in ("train_items", "calibration_items", "skipped",
                                                "optimizer_updates", "epoch_loss", "peak_device_bytes")},
            "peak_process_bytes": _peak_process_bytes(), "elapsed_seconds": round(elapsed, 3),
        }
        (run / "run.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        _require(not output.exists(), "output directory: already exists")
        run.rename(output)
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--export-dir", required=True, type=Path, help="Output of training_export.")
    parser.add_argument("--model", required=True, type=Path, help="Pinned base Laya directory.")
    parser.add_argument("--assets", required=True, type=Path, help="Local Laya inventory.")
    parser.add_argument("--output-dir", required=True, type=Path, help="New directory under runs/.")
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--epochs", type=int, default=1)
    parser.add_argument("--micro-batch", type=int, default=1)
    parser.add_argument("--grad-accum", type=int, default=8)
    parser.add_argument("--freeze-encoder", action="store_true", help="Train only the decision head.")
    parser.add_argument("--device", choices=("mps", "cpu"), default="mps")
    args = parser.parse_args(argv)
    try:
        recipe = Recipe(args.seed, args.epochs, args.micro_batch, args.grad_accum, args.freeze_encoder)
        record = train(args.export_dir, args.model, args.assets, args.output_dir, recipe, device=args.device)
    except (ContractError, RuntimeFailure) as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("Could not read the export or publish the run", file=sys.stderr)
        return 2
    print(f"Trained {record['variant']} on {record['train_items']} examples with "
          f"{record['optimizer_updates']} updates.\nInventory SHA-256: {record['inventory_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
