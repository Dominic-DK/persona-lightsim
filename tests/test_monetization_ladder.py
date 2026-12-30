#!/usr/bin/env python3
"""Unit tests for Stage 2 monetization_ladder.py (prepare, aggregate, UUID/duplicate/missing gates, and epistemic separation)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "monetization_ladder.py"
SKILL_SCRIPT = (
    Path(__file__).resolve().parent.parent
    / ".claude"
    / "skills"
    / "persona-lightsim"
    / "scripts"
    / "monetization_ladder.py"
)


def test_monetization_ladder_end_to_end() -> None:
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        personas = [
            {"idx": 0, "uuid": "u-000", "persona_name": "김하나", "age": 28, "sex": "여자"},
            {"idx": 1, "uuid": "u-001", "persona_name": "배병훈", "age": 52, "sex": "남자"},
            {"idx": 2, "uuid": "u-002", "persona_name": "김윤서", "age": 19, "sex": "여자"},
            {"idx": 3, "uuid": "u-003", "persona_name": "정세영", "age": 21, "sex": "여자"},
        ]
        p_path = root / "personas.jsonl"
        p_path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in personas) + "\n", encoding="utf-8")

        base_dir = root / "base_judg"
        base_dir.mkdir()
        base_rows = [
            {"idx": 0, "uuid": "u-000", "adoption": "yes", "payment": "freemium", "purchase_w4": "none", "score": 4, "objection": "무료 충분"},
            {"idx": 1, "uuid": "u-001", "adoption": "yes", "payment": "freemium", "purchase_w4": "trial_only", "score": 4, "objection": "품질 미검증"},
            {"idx": 2, "uuid": "u-002", "adoption": "yes", "payment": "freemium", "purchase_w4": "none", "score": 4, "objection": "무소득"},
            {"idx": 3, "uuid": "u-003", "adoption": "no", "payment": "none", "purchase_w4": "none", "score": 2, "objection": "수요 없음"},
        ]
        (base_dir / "pass2_batch1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in base_rows) + "\n", encoding="utf-8")

        cfg = root / "cfg.json"
        cfg.write_text(json.dumps({"product_name": "TestApp", "base_lifetime_krw": 59000, "micro_credit_krw": 5500}), encoding="utf-8")

        s2 = root / "stage2"
        r1 = subprocess.run(
            [sys.executable, str(SKILL_SCRIPT), "prepare", "--personas", str(p_path), "--baseline-judgments", str(base_dir), "--config", str(cfg), "--scope", "active_only", "--out", str(s2)],
            capture_output=True,
            text=True,
            check=True,
        )
        assert "3 personas" in r1.stdout

        ladder_rows = [
            {"idx": 0, "uuid": "u-000", "preferred_model": "micro_credit", "wtp_low": "buy", "wtp_base": "no", "wtp_high": "no", "max_one_time_krw": 9900, "ad_reaction": "accept_only", "refusal_type": "free_limit_paradox", "reason": "월 무료 한도로 충분", "dealbreaker": "정기구독"},
            {"idx": 1, "uuid": "u-001", "preferred_model": "lifetime", "wtp_low": "buy", "wtp_base": "buy", "wtp_high": "buy", "max_one_time_krw": 70000, "ad_reaction": "churn_brand_damage", "refusal_type": "quality_unproven", "reason": "성능 입증 시 7만원 프로팩 수용", "dealbreaker": "광고"},
            {"idx": 2, "uuid": "u-002", "preferred_model": "free_rewarded_ad", "wtp_low": "no", "wtp_base": "no", "wtp_high": "no", "max_one_time_krw": 0, "ad_reaction": "accept_and_share", "refusal_type": "budget_zero", "reason": "보상광고 시청 및 지인 추천", "dealbreaker": "구독"},
        ]
        (s2 / "judgments" / "ladder_batch1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in ladder_rows) + "\n", encoding="utf-8")

        r2 = subprocess.run(
            [sys.executable, str(SCRIPT), "aggregate", "--personas", str(p_path), "--baseline-judgments", str(base_dir), "--ladder-judgments", str(s2 / "judgments"), "--spec", str(s2 / "ladder_spec.json"), "--out", str(s2 / "aggregate")],
            capture_output=True,
            text=True,
            check=True,
        )
        assert "gate=PASS" in r2.stdout
        agg = json.loads((s2 / "aggregate" / "ladder_aggregate.json").read_text(encoding="utf-8"))
        assert agg["valid_n"] == 3
        assert agg["id_violation_count"] == 0
        assert agg["missing_count"] == 0
        assert agg["duplicate_count"] == 0
        assert agg["vs_stage1_cash_mcnemar"]["upgraded_0_to_1"] == 2
        assert agg["vs_stage1_cash_mcnemar"]["exact_two_sided_p"] == 0.5
        assert agg["vs_stage1_cash_mcnemar"]["is_real_market_significance"] is False
        assert agg["intent_vs_real_conversion"]["observed_real_purchase_rate"]["status"] == "UNMEASURED"
        assert agg["intent_vs_real_conversion"]["observed_real_purchase_rate"]["base_pct"] is None
        assert agg["price_elasticity"]["high"]["buy_n"] == 1
        assert agg["price_elasticity"]["low"]["buy_n"] == 2
        assert 0 in agg["stage3_idi_recommended_idxs"]
        assert 1 in agg["stage3_idi_recommended_idxs"]

        summary_md = (s2 / "aggregate" / "ladder_summary.md").read_text(encoding="utf-8")
        assert "실제 시장 통계 유의성 아님" in summary_md
        assert "UNMEASURED" in summary_md

        # Duplicate idx MUST NOT be silently overwritten — must fail gate
        dup_rows = ladder_rows + [dict(ladder_rows[0], preferred_model="lifetime")]
        (s2 / "judgments" / "ladder_batch1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in dup_rows) + "\n", encoding="utf-8")
        r_dup = subprocess.run(
            [sys.executable, str(SCRIPT), "aggregate", "--personas", str(p_path), "--baseline-judgments", str(base_dir), "--ladder-judgments", str(s2 / "judgments"), "--spec", str(s2 / "ladder_spec.json"), "--out", str(s2 / "agg_dup")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert r_dup.returncode != 0
        agg_dup = json.loads((s2 / "agg_dup" / "ladder_aggregate.json").read_text(encoding="utf-8"))
        assert agg_dup["duplicate_count"] == 1

        # Missing UUID MUST fail gate
        no_uid_rows = [dict(r) for r in ladder_rows]
        del no_uid_rows[0]["uuid"]
        (s2 / "judgments" / "ladder_batch1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in no_uid_rows) + "\n", encoding="utf-8")
        r_nouid = subprocess.run(
            [sys.executable, str(SCRIPT), "aggregate", "--personas", str(p_path), "--baseline-judgments", str(base_dir), "--ladder-judgments", str(s2 / "judgments"), "--spec", str(s2 / "ladder_spec.json"), "--out", str(s2 / "agg_nouid")],
            capture_output=True,
            text=True,
            check=False,
        )
        assert r_nouid.returncode != 0


class MonetizationLadderTest(unittest.TestCase):
    def test_end_to_end_and_strict_gates(self) -> None:
        test_monetization_ladder_end_to_end()


if __name__ == "__main__":
    unittest.main()
