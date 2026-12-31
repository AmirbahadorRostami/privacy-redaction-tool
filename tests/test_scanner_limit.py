"""Known-answer checks on fictional prompts for the redact-everything rule."""
import json

import pytest

from redact import scanner_limit
from redact.contracts import ContractError
from redact.scanner import SCANNER_REVISION
from test_evaluate import POLICY_ID, POLICY_REVISION, example

TEXT = "My tenant Maya Chen moves in on June 3. Her codeword is bluebird."


def bundle(*labels):
    return {"schema_version": 1, "kind": "adjudicated", "policy_id": POLICY_ID,
            "policy_revision": POLICY_REVISION, "reviewer_ids": ["fixture-one", "fixture-two"],
            "examples": list(labels)}


def case(split="dev"):
    name, date, word = (TEXT.index(value) for value in ("Maya", "June", "bluebird"))
    return example("p1", TEXT, split=split,
                   sensitive=((name, name + 9, "PERSON", "REDACT"),
                              (word, word + 8, "PERSON", "REDACT")),
                   safe=((date, date + 6),))


def test_every_candidate_is_redacted_and_misses_stay_exposed():
    row, label = case()
    result = scanner_limit.measure([row], bundle(label))
    assert (result["scanner_revision"], result["prompts"], result["candidates"]) == (SCANNER_REVISION, 1, 2)
    assert result["residual_exposure"] == {"numerator": 1, "denominator": 2, "rate": 0.5}
    assert result["required_detail_damage"] == {"numerator": 1, "denominator": 1, "rate": 1.0}
    assert TEXT not in json.dumps(result)


def test_held_out_prompts_are_refused():
    row, label = case(split="test")
    with pytest.raises(ContractError):
        scanner_limit.measure([row], bundle(label))
    with pytest.raises(ContractError):
        scanner_limit.measure([], bundle(label))


def test_command_refuses_held_out_inputs_before_opening_labels(tmp_path, capsys):
    row, _ = case(split="test")
    inputs = tmp_path / "inputs.jsonl"
    inputs.write_text(json.dumps(row) + "\n")
    missing = tmp_path / "labels-that-must-not-be-read.json"
    assert scanner_limit.main(["--inputs", str(inputs), "--annotations", str(missing)]) == 2
    assert "development-only prompts" in capsys.readouterr().err
