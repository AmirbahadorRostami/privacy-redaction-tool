"""Verify, load and preview a locally trained Laya checkpoint.

A trained checkpoint is identified by its seed and the SHA-256 of its inventory. The
base pins stay in laya_runtime.py and still govern the shared tokenizer and encoder
configuration. A trained result never carries the base identity.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

from .contracts import ACTIONS, ContractError, DetectorConfig, _hash, _require, validate
from .detectors.laya import detect_variant
from . import laya_runtime
from .laya_runtime import MODEL_REVISION, PACKAGE_VERSION, LocalLayaRuntime
from .policy import load_policy
from .render import preview
from .smoke import read_json
from .smoke_probe import file_hash

TRAINED_FILES = ("model.safetensors", "rl_agent_config.json")
SHARED_FILES = ("encoder/config.json", "tokenizer/tokenizer.json", "tokenizer/tokenizer_config.json")
INVENTORY_FIELDS = {"schema_version", "variant", "seed", "base_revision", "laya_version",
                    "examples_sha256", "files"}
# Fictional. The first repeats one date with two meanings, the last has no candidates.
RELOAD_PROMPTS = ("Born May 12. Due May 12.",
                  "My name is Zoe Vale. My email is river@example.org.",
                  "Summarize the meeting notes.")


def variant_id(seed):
    return f"laya-ft-s{seed}"


def _check_files(files):
    """Require new weights around the unchanged base tokenizer and encoder configuration."""
    _require(type(files) is dict and set(files) == {*TRAINED_FILES, *SHARED_FILES}, "checkpoint files")
    for digest in files.values():
        _hash(digest, "checkpoint file hash")
    pins = laya_runtime.PINNED_SHA256
    _require(all(files[name] == pins[name] for name in SHARED_FILES), "checkpoint base files")
    _require(files["model.safetensors"] != pins["model.safetensors"], "untrained checkpoint")


def _hash_checkpoint(directory):
    directory = Path(directory)
    _require(directory.is_dir() and not directory.is_symlink(), "checkpoint directory")
    entries = list(directory.rglob("*"))
    _require(not any(path.is_symlink() for path in entries), "checkpoint symlink")
    names = {path.relative_to(directory).as_posix() for path in entries if not path.is_dir()}
    _require(names == {*TRAINED_FILES, *SHARED_FILES}, "checkpoint files")
    return {name: file_hash(directory / name) for name in sorted(names)}


def write_inventory(checkpoint, path, *, seed, examples_sha256):
    """Record a new trained checkpoint and return the inventory SHA-256 that names it."""
    files = _hash_checkpoint(checkpoint)
    _check_files(files)
    Path(path).write_text(json.dumps({
        "schema_version": "1", "variant": variant_id(seed), "seed": seed,
        "base_revision": MODEL_REVISION, "laya_version": PACKAGE_VERSION,
        "examples_sha256": examples_sha256, "files": files}, indent=2) + "\n", encoding="utf-8")
    return file_hash(path)


def _read_inventory(path, expected_sha256):
    _hash(expected_sha256, "inventory hash")
    _require(file_hash(path) == expected_sha256, "changed checkpoint inventory")
    inventory = read_json(path)
    _require(type(inventory) is dict and set(inventory) == INVENTORY_FIELDS, "inventory fields")
    seed = inventory["seed"]
    _require(type(seed) is int and seed >= 0 and inventory["variant"] == variant_id(seed),
             "inventory variant")
    _require((inventory["schema_version"], inventory["base_revision"], inventory["laya_version"])
             == ("1", MODEL_REVISION, PACKAGE_VERSION), "inventory base")
    _hash(inventory["examples_sha256"], "inventory examples hash")
    _check_files(inventory["files"])
    return inventory


class TrainedLayaRuntime(LocalLayaRuntime):
    """The base runtime boundary with a trained inventory instead of the base pins.

    The caller supplies the expected inventory SHA-256 from a trusted record, so
    exchanging whole runs is rejected as well as changing single files.
    """

    def __init__(self, model_dir, inventory_path, inventory_sha256, *, device="mps"):
        super().__init__(model_dir, inventory_path, device=device)
        self._inventory_sha256 = inventory_sha256
        self.variant = _read_inventory(self._assets_path, inventory_sha256)["variant"]
        self.revision = f"{self.variant}-{inventory_sha256}"

    def _verify_assets(self):
        inventory = _read_inventory(self._assets_path, self._inventory_sha256)
        _require(_hash_checkpoint(self._model_dir) == inventory["files"], "changed checkpoint")


def analyze(text, policy, runtime, *, input_revision):
    """Return the detection and shared preview for one trained-variant attempt."""
    _require(type(runtime) is TrainedLayaRuntime, "trained runtime")
    config = DetectorConfig(runtime.variant, runtime.revision, policy.policy_id, policy.revision)
    detection = detect_variant(text, policy, config, input_revision=input_revision, runtime=runtime,
                               detector_id=runtime.variant, revision=runtime.revision)
    validated = validate(text, detection, input_revision=input_revision, config=config)
    return detection, preview(text, validated, input_revision=input_revision, config=config)


def main(argv=None):
    """Reload one trained run offline and check decisions and previews on fictional text."""
    parser = argparse.ArgumentParser(description=main.__doc__)
    parser.add_argument("--run-dir", required=True, type=Path, help="Output of laya_training.")
    parser.add_argument("--inventory-sha256", required=True, help="Printed by laya_training.")
    parser.add_argument("--policy", type=Path, default=Path("config/privacy-policy-v1.0.json"))
    parser.add_argument("--device", choices=("mps", "cpu"), default="mps")
    args = parser.parse_args(argv)
    try:
        policy = load_policy(args.policy)
        runtime = TrainedLayaRuntime(args.run_dir / "checkpoint", args.run_dir / "inventory.json",
                                     args.inventory_sha256, device=args.device)
        record = read_json(args.run_dir / "run.json")
        _require(type(record) is dict and record.get("inventory_sha256") == args.inventory_sha256,
                 "run record")
        actions, empty = Counter(), 0
        for number, text in enumerate(RELOAD_PROMPTS, 1):
            detection, _ = analyze(text, policy, runtime, input_revision=f"reload-{number}")
            if detection.status == "ERROR":
                raise ContractError(f"Reload check failed: {detection.error_code}")
            actions.update(finding.action for finding in detection.findings)
            empty += not detection.findings
    except ContractError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("Could not read the policy or trained run", file=sys.stderr)
        return 2
    print(json.dumps({"variant": runtime.variant, "inventory_sha256": args.inventory_sha256,
                      "device": args.device, "previews": len(RELOAD_PROMPTS),
                      "empty_scan_previews": empty,
                      "decisions": {action: actions[action] for action in ACTIONS}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
