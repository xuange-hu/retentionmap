"""retentionmap - cross-system retention policy consistency auditor.

Zero dependency. Distinct detector; shared evidence-first report core.
Every finding carries source, line, rule id and a truncated raw evidence line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from ._core import (SEVERITIES, SEV_ORDER, Finding, Report, Rule, build_report,
                    make, passes, render_json, render_text)

RULES: tuple[Rule, ...] = (
    Rule("RM001", 'conflicting retention across systems', "critical", 'same data type has a retention spread greater than one year'),
    Rule("RM002", 'decade-long retention without legal hold', "high", 'data is kept over ten years with no legal hold justification'),
    Rule("RM003", 'legal hold with immediate deletion', "high", 'policy declares legal hold and zero-day retention simultaneously'),
    Rule("RM004", 'data type missing in some systems', "medium", 'a declared data type has no retention policy in other systems'),
)
RULE_BY_ID = {r.id: r for r in RULES}


def audit_text(text: str, source: str = "policies.json") -> Report:
    findings = []
    try:
        data = json.loads(text)
    except (ValueError, TypeError):
        report = build_report([])
        report.errors.append("input is not valid JSON")
        return report
    policies = data.get("policies", [])
    if not isinstance(policies, list):
        report = build_report([])
        report.errors.append("policies must be a JSON array")
        return report
    groups = {}
    systems = set()
    scanned = 0
    for idx, policy in enumerate(policies, 1):
        if not isinstance(policy, dict):
            continue
        scanned += 1
        system = str(policy.get("system", ""))
        dtype = str(policy.get("data_type", ""))
        try:
            days = int(policy.get("retention_days", 0))
        except (ValueError, TypeError):
            days = 0
        legal_hold = bool(policy.get("legal_hold"))
        systems.add(system)
        groups.setdefault(dtype, []).append((idx, days, legal_hold, system))
        if days > 3650 and not legal_hold:
            findings.append(make(RULE_BY_ID, source, idx, "RM002",
                                 f"system={system} data_type={dtype} days={days}"))
        if days == 0 and legal_hold:
            findings.append(make(RULE_BY_ID, source, idx, "RM003",
                                 f"system={system} data_type={dtype} legal_hold=true retention=0"))
    for dtype, entries in sorted(groups.items()):
        values = [entry[1] for entry in entries]
        spread = max(values) - min(values)
        if spread > 365:
            names = sorted({entry[3] for entry in entries})
            findings.append(make(RULE_BY_ID, source, entries[0][0], "RM001",
                                 f"data_type={dtype} spread={spread}d systems={names}"))
        covered = {entry[3] for entry in entries}
        missing = sorted(systems - covered)
        if missing:
            findings.append(make(RULE_BY_ID, source, entries[0][0], "RM004",
                                 f"data_type={dtype} missing_systems={missing}"))
    return build_report(findings, scanned=scanned)


def audit_file(path, *extra):
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as exc:
        report = Report()
        report.errors.append(str(exc))
        return report
    return audit_text(text, path.replace("\\", "/").split("/")[-1], *extra)
