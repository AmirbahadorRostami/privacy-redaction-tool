"""Resolve detector spans and render automatic previews without model dependencies."""
from dataclasses import dataclass

from redact.contracts import (ContractError, DetectorConfig, ValidatedDetection, validate)


@dataclass(frozen=True)
class ResolvedSpan:
    start: int
    end: int
    category: str
    action: str
    finding_ids: tuple[str, ...]


def resolve(text: str, validated: ValidatedDetection, *, input_revision: str,
            config: DetectorConfig) -> tuple[ResolvedSpan, ...]:
    detection = _checked_detection(text, validated, input_revision=input_revision, config=config)
    if detection.status == "ERROR":
        raise ContractError("Invalid resolution status")
    findings = sorted(detection.findings,
                      key=lambda f: (f.start, f.end, f.finding_id))
    groups = []
    members = []
    end = 0
    for finding in findings:
        if members and finding.start >= end:
            groups.append(_component(members, end))
            members = []
        members.append(finding)
        end = max(end, finding.end)
    if members:
        groups.append(_component(members, end))
    return tuple(groups)


def _component(members, end):
    categories = {f.category for f in members}
    actions = {f.action for f in members}
    return ResolvedSpan(
        members[0].start, end,
        next(iter(categories)) if len(categories) == 1 else "ENTITY",
        next(iter(actions)) if len(actions) == 1 else "REVIEW",
        tuple(f.finding_id for f in members),
    )


def _checked_detection(text, validated, *, input_revision, config):
    if type(validated) is not ValidatedDetection:
        raise ContractError("Invalid validated detection")
    return validate(text, validated.detection, input_revision=input_revision,
                    config=config).detection
