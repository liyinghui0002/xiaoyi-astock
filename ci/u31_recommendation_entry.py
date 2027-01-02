# -*- coding: utf-8 -*-
"""Single read-only U31 recommendation entry.

This entry builds the evidence matrix and obtains the current registry manifest
internally. Callers cannot supply or override the manifest.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from ci.u31_resonance_evidence_matrix import build_matrix
from core.u31_matrix_decision_adapter import (
    evaluate_u31_matrix_candidates_from_authority,
)
from core.u31_reason_fusion import build_u31_reason_fusion
from core.u31_declared_reason_relations import build_u31_declared_reason_relations

REPORT_CONTRACT = "U31_READ_ONLY_RECOMMENDATION_REPORT_V1"


def build_u31_recommendation_report(
    outputs_dir: str | Path,
    data_date: str,
    *,
    facts_dir: str | Path | None = None,
    review_lag_hours: int = 4,
    fusion_views: list[str] | None = None,
    risk_reviews: dict[str, dict[str, Any]] | None = None,
    reason_relation_registry: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build matrix + candidate assessments using the current authoritative registry."""
    matrix = build_matrix(
        Path(outputs_dir),
        data_date,
        Path(facts_dir) if facts_dir is not None else None,
        review_lag_hours=review_lag_hours,
        fusion_views=fusion_views,
    )
    for item in matrix.get("items", []):
        if not isinstance(item, dict):
            continue
        divergence = item.get("divergence")
        opposing_reasons = (
            divergence.get("opposing_reasons", [])
            if isinstance(divergence, dict) else []
        )
        item["reason_fusion"] = build_u31_reason_fusion(
            item.get("unit_evidence"),
            opposing_reasons,
        )
        # Optional relation candidates are explanatory only; they never alter decisions.
        if reason_relation_registry is not None:
            item["reason_fusion"]["declared_reason_relations"] = (
                build_u31_declared_reason_relations(item.get("unit_evidence"), reason_relation_registry)
            )
    assessment = evaluate_u31_matrix_candidates_from_authority(
        matrix,
        risk_reviews=risk_reviews,
    )
    status = (
        "candidate_assessed"
        if matrix.get("status") == "matrix_ready"
        and assessment.get("status") == "candidate_assessed"
        else "unknown"
    )
    return {
        "report_contract": REPORT_CONTRACT,
        "status": status,
        "data_date": data_date,
        "matrix_status": matrix.get("status"),
        "matrix": matrix,
        "candidate_assessment": assessment,
        "manifest_provenance": assessment.get("manifest_provenance"),
        "score_calculated": False,
        "ranking": False,
        "registered": False,
        "scheduled": False,
        "deployed": False,
        "production_enabled": False,
        "upstream_modified": False,
        "note": (
            "U31唯一只读候选入口；权威manifest在内部新鲜构建，调用方不能注入注册名单。"
            "风险reviewer身份和证据内容未认证前保持pending；本入口不注册、不调度、不部署、不写回上游。"
        ),
    }


def _load_reason_relation_registry(path: str | None) -> dict[str, Any] | None:
    if not path:
        return None
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"_invalid_registry_load": True}
    return value if isinstance(value, dict) else {"_invalid_registry_load": True}


def _load_risk_reviews(path: str | None) -> dict[str, dict[str, Any]] | None:
    if not path:
        return None
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(value, dict):
        return None
    return {
        str(symbol): review
        for symbol, review in value.items()
        if isinstance(symbol, str) and isinstance(review, dict)
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="U31 read-only recommendation candidate entry")
    parser.add_argument("--outputs-dir", required=True)
    parser.add_argument("--data-date", required=True)
    parser.add_argument("--facts-dir")
    parser.add_argument("--review-lag-hours", type=int, default=4)
    parser.add_argument("--fusion-view", action="append", default=[])
    parser.add_argument("--risk-review-json")
    parser.add_argument("--reason-relation-registry-json")
    parser.add_argument("--output")
    args = parser.parse_args(argv)

    report = build_u31_recommendation_report(
        args.outputs_dir,
        args.data_date,
        facts_dir=args.facts_dir,
        review_lag_hours=args.review_lag_hours,
        fusion_views=args.fusion_view,
        risk_reviews=_load_risk_reviews(args.risk_review_json),
        reason_relation_registry=_load_reason_relation_registry(args.reason_relation_registry_json),
    )
    rendered = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    if args.output:
        output_path = Path(args.output).resolve()
        outputs_root = Path(args.outputs_dir).resolve()
        if output_path == outputs_root or outputs_root in output_path.parents:
            parser.error("U31 report output must not be written inside shared upstream outputs")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
