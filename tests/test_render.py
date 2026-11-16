"""Fictional rendering examples with hand-counted original Unicode offsets."""
from dataclasses import replace
from hashlib import sha256
from itertools import permutations

import pytest

from redact.contracts import (ContractError, Detection, DetectorConfig, Finding,
                              ValidatedDetection, validate)
from redact.render import resolve

CONFIG = DetectorConfig("fixture", "v1", "privacy-policy-v1.0", "a" * 64)


def finding(identifier, start, end, action="REDACT", category="PERSON"):
    return Finding(identifier, start, end, category, action, "fictional-fixture")


def detection(text, findings=(), **changes):
    record = Detection("fixture", CONFIG, "input-1", sha256(text.encode()).hexdigest(),
                       "COMPLETE", findings)
    return replace(record, **changes)


def validated(text, findings=()):
    return validate(text, detection(text, findings), input_revision="input-1", config=CONFIG)


def resolved(text, findings=()):
    return resolve(text, validated(text, findings), input_revision="input-1", config=CONFIG)


def summary(groups):
    return [(g.start, g.end, g.category, g.action, g.finding_ids) for g in groups]


def test_empty_findings_resolve_to_no_spans():
    assert resolved("clean fictional text") == ()


@pytest.mark.parametrize("action", ["REDACT", "KEEP", "REVIEW"])
def test_disjoint_and_adjacent_spans_stay_separate(action):
    # Accidentally treating adjacency as overlap destroys independent decisions.
    assert summary(resolved("abcdefghij", (finding("c", 7, 9, action),
        finding("b", 2, 4, action), finding("a", 0, 2, action)))) == [
        (0, 2, "PERSON", action, ("a",)), (2, 4, "PERSON", action, ("b",)),
        (7, 9, "PERSON", action, ("c",))]


def test_equivalent_duplicates_have_one_span_and_preserve_all_ids():
    a = finding("a", 1, 4)
    b = replace(a, finding_id="b", origin="second-fixture", score=0.5)
    assert summary(resolved("abcdefghij", (b, a))) == [
        (1, 4, "PERSON", "REDACT", ("a", "b"))]


def test_nested_and_transitive_redactions_merge_to_original_union():
    assert summary(resolved("abcdefghij", (finding("c", 5, 9),
        finding("inside", 1, 2), finding("b", 3, 7), finding("a", 0, 4)))) == [
        (0, 9, "PERSON", "REDACT", ("a", "inside", "b", "c"))]


def test_overlapping_categories_use_generic_entity_for_union():
    assert summary(resolved("abcdefghij", (finding("name", 0, 4),
        finding("home", 2, 8, category="HOME_ADDRESS")))) == [
        (0, 8, "ENTITY", "REDACT", ("name", "home"))]


@pytest.mark.parametrize("actions", [("REDACT", "KEEP"), ("KEEP", "REDACT"),
    ("REDACT", "REVIEW"), ("REVIEW", "REDACT"), ("KEEP", "REVIEW"),
    ("REVIEW", "KEEP"), ("REVIEW", "REVIEW")])
def test_conflicting_or_review_actions_make_whole_overlap_review(actions):
    assert summary(resolved("abcdefghij", (finding("a", 0, 5, actions[0]),
        finding("b", 3, 8, actions[1])))) == [
        (0, 8, "PERSON", "REVIEW", ("a", "b"))]


def test_keep_bridge_prevents_two_silent_partial_redactions():
    assert summary(resolved("abcdefghij", (finding("left", 0, 3),
        finding("bridge", 2, 7, "KEEP"), finding("right", 6, 9)))) == [
        (0, 9, "PERSON", "REVIEW", ("left", "bridge", "right"))]


def test_resolution_is_order_independent_and_keeps_detection_immutable():
    text = "abcdefghij"
    findings = (finding("z", 2, 6), finding("a", 2, 6), finding("keep", 8, 9, "KEEP"))
    original = validated(text, findings)
    for order in permutations(findings):
        assert summary(resolved(text, order)) == [
            (2, 6, "PERSON", "REDACT", ("a", "z")),
            (8, 9, "PERSON", "KEEP", ("keep",))]
    with pytest.raises(AttributeError):
        resolve(text, original, input_revision="input-1", config=CONFIG)[0].end = 9
    assert original.detection.findings == findings


@pytest.mark.parametrize("change", ["revision", "source", "config", "policy", "bounds"])
def test_resolver_revalidates_public_wrapper_before_using_any_span(change):
    text = "fictional sentinel"
    record = detection(text, (finding("first", 0, 3),))
    if change == "revision":
        record = replace(record, input_revision="late")
    elif change == "source":
        record = replace(record, input_sha256="b" * 64)
    elif change == "config":
        record = replace(record, config=replace(CONFIG, revision="v2"))
    elif change == "policy":
        record = replace(record, config=replace(CONFIG, policy_revision="b" * 64))
    else:
        record = replace(record, findings=(*record.findings, finding("bad", 1, 99)))
    with pytest.raises(ContractError) as exc:
        resolve(text, ValidatedDetection(record), input_revision="input-1", config=CONFIG)
    assert text not in str(exc.value)


@pytest.mark.parametrize("wrapper", [None, "fictional sentinel", 1,
    ValidatedDetection(None), ValidatedDetection("fictional sentinel")])
def test_resolver_rejects_invalid_wrapper_with_sanitized_contract_error(wrapper):
    with pytest.raises(ContractError) as exc:
        resolve("fictional sentinel", wrapper, input_revision="input-1", config=CONFIG)
    assert "fictional sentinel" not in str(exc.value)


def test_resolver_rejects_error_instead_of_suggesting_successful_empty_findings():
    text = "fictional sentinel"
    error = detection(text, status="ERROR", error_code="TIMEOUT")
    with pytest.raises(ContractError):
        resolve(text, ValidatedDetection(error), input_revision="input-1", config=CONFIG)
