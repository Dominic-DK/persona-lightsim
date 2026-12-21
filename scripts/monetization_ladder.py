#!/usr/bin/env python3
"""Stage 2 Monetization Elasticity & Model-Fit Ladder for persona-lightsim v2.1.

Turns Stage 1 baseline screening (Pass 2) into a paired Stage 2 monetization stress-test:
  1. Price Elasticity Ladder: Low (-35% to -50%), Base (current), High (+30% to +50% w/ quality proof)
  2. Monetization Model Head-to-Head:
     - free_rewarded_ad (opt-in rewarded ad unlock + viral/brand-damage check)
     - micro_credit (non-expiring credit pack or non-auto-renewing short pass)
     - subscription (monthly / yearly auto-renewing)
     - lifetime (one-time permanent unlock)
     - free_only / reject (separating free_limit_paradox vs structural_ceiling)
  3. Deterministic Revenue Index, Exact McNemar p-value vs Stage 1, and Stage 3 IDI target selector.

Zero external dependencies (Python stdlib only).
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

VALID_MODELS = {
    "free_rewarded_ad",
    "micro_credit",
    "subscription",
    "lifetime",
    "free_only",
    "reject",
}
VALID_ELASTICITY = {"buy", "maybe", "no"}
VALID_AD_REACTION = {"accept_and_share", "accept_only", "reluctant", "churn_brand_damage"}
VALID_REFUSAL_TYPE = {"none", "free_limit_paradox", "subscription_fatigue", "quality_unproven", "structural_ceiling", "budget_zero"}
STAGE1_PAID = {"paid", "monthly", "yearly", "lifetime"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_jsonl(path: str) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    if not path or not os.path.exists(path):
        return rows
    with open(path, encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            if "idx" not in r:
                r["idx"] = i
            rows.append(r)
    return rows


def load_judgment_glob(path_or_dir: str, prefix: str = "pass2") -> Dict[int, Dict[str, Any]]:
    p = Path(path_or_dir)
    files: List[Path] = []
    if p.is_file():
        files = [p]
    elif p.is_dir():
        files = sorted(Path(f) for f in glob.glob(str(p / f"{prefix}_*.jsonl")))
        if not files:
            files = sorted(p.glob("*.jsonl"))
    else:
        files = sorted(Path(f) for f in glob.glob(path_or_dir))

    out: Dict[int, Dict[str, Any]] = {}
    for fp in files:
        for r in load_jsonl(str(fp)):
            out[int(r["idx"])] = r
    return out


def exact_mcnemar_two_sided(b: int, c: int) -> float:
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / (2 ** n)
    return round(min(1.0, 2.0 * tail), 4)


def _is_stage1_paid(row: Dict[str, Any]) -> bool:
    if str(row.get("purchase_w4") or "") in {"monthly", "yearly", "lifetime"}:
        return True
    return str(row.get("payment") or "") in STAGE1_PAID


def cmd_prepare(args: argparse.Namespace) -> int:
    personas = load_jsonl(args.personas)
    if not personas:
        raise SystemExit(f"Personas file empty or missing: {args.personas}")
    by_idx = {int(p["idx"]): p for p in personas}
    base_map = load_judgment_glob(args.baseline_judgments, prefix=args.baseline_pass)
    if not base_map:
        raise SystemExit(f"Baseline judgments empty or missing: {args.baseline_judgments}")

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8")) if args.config and os.path.exists(args.config) else {}
    low_mult = float(cfg.get("low_multiplier", 0.55))
    high_mult = float(cfg.get("high_multiplier", 1.40))
    base_mo = int(cfg.get("base_monthly_krw", 4900))
    base_yr = int(cfg.get("base_yearly_krw", 35000))
    base_lt = int(cfg.get("base_lifetime_krw", 59000))
    micro_price = int(cfg.get("micro_credit_krw", 7900))
    micro_label = str(cfg.get("micro_credit_label", "비만료 소액 팩 / 비자동갱신 3개월 단기 패스"))
    ad_spec = str(cfg.get("rewarded_ad_spec", "기본 화면 무광고 유지, 고급 기능 저장/실행 시에만 선택형 30초 보상 광고 1편 시청"))
    ad_ecpm_krw = float(cfg.get("rewarded_ad_ecpm_krw", 12000.0))

    price_ladder = {
        "low": {
            "label": f"인하안 (-{round((1 - low_mult) * 100)}%)",
            "monthly_krw": round(base_mo * low_mult / 100) * 100,
            "yearly_krw": round(base_yr * low_mult / 1000) * 1000,
            "lifetime_krw": round(base_lt * low_mult / 1000) * 1000,
        },
        "base": {
            "label": "기준안 (현재)",
            "monthly_krw": base_mo,
            "yearly_krw": base_yr,
            "lifetime_krw": base_lt,
        },
        "high": {
            "label": f"인상·프로안 (+{round((high_mult - 1) * 100)}%, 품질·신뢰 입증 전제)",
            "monthly_krw": round(base_mo * high_mult / 100) * 100,
            "yearly_krw": round(base_yr * high_mult / 1000) * 1000,
            "lifetime_krw": round(base_lt * high_mult / 1000) * 1000,
        },
    }

    selected_idxs: List[int] = []
    for idx in sorted(by_idx.keys()):
        b = base_map.get(idx)
        if not b:
            continue
        if args.scope == "active_only" and b.get("adoption") not in ("yes", "maybe"):
            continue
        selected_idxs.append(idx)

    out_dir = Path(args.out)
    slices_dir = out_dir / "slices"
    judg_dir = out_dir / "judgments"
    agg_dir = out_dir / "aggregate"
    for d in (slices_dir, judg_dir, agg_dir):
        d.mkdir(parents=True, exist_ok=True)

    enriched: List[Dict[str, Any]] = []
    for idx in selected_idxs:
        p = dict(by_idx[idx])
        b = base_map[idx]
        p["stage1_baseline"] = {
            "adoption": b.get("adoption"),
            "payment": b.get("payment"),
            "purchase_w4": b.get("purchase_w4"),
            "score": b.get("score"),
            "objection": b.get("objection"),
        }
        enriched.append(p)

    batch_size = max(1, int(args.batch_size))
    slice_files: List[str] = []
    for bi in range(0, len(enriched), batch_size):
        chunk = enriched[bi : bi + batch_size]
        sf = slices_dir / f"ladder_batch{bi // batch_size + 1}.jsonl"
        sf.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in chunk) + "\n", encoding="utf-8")
        slice_files.append(str(sf))

    spec = {
        "created_at": _now(),
        "epistemic_label": "합성 응답 · 검증 전 가설 (Stage 2 Monetization Ladder)",
        "product_name": cfg.get("product_name", "Target App"),
        "scope": args.scope,
        "target_count": len(enriched),
        "target_idxs": selected_idxs,
        "price_ladder": price_ladder,
        "micro_credit": {"krw": micro_price, "label": micro_label},
        "rewarded_ad": {"spec": ad_spec, "ecpm_krw": ad_ecpm_krw, "assumed_ads_per_month": float(cfg.get("assumed_ads_per_month", 8.0))},
        "slice_files": slice_files,
        "output_schema": {
            "idx": "int (verbatim from slice)",
            "uuid": "str (verbatim from slice)",
            "preferred_model": "free_rewarded_ad|micro_credit|subscription|lifetime|free_only|reject",
            "wtp_low": "buy|maybe|no",
            "wtp_base": "buy|maybe|no",
            "wtp_high": "buy|maybe|no",
            "max_one_time_krw": "int (0 if refuses cash payment)",
            "ad_reaction": "accept_and_share|accept_only|reluctant|churn_brand_damage",
            "refusal_type": "none|free_limit_paradox|subscription_fatigue|quality_unproven|structural_ceiling|budget_zero",
            "reason": "1-2 sentences grounded in persona profile & Stage 1 objection",
            "dealbreaker": "exact dealbreaker or null",
        },
    }
    (out_dir / "ladder_spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")

    prompt_md = f"""# Stage 2 가격 탄력성 및 수익모델 분기 배치 판정 프롬프트

> **합성 응답 · 검증 전 가설** — 아첨 편향 금지. Stage 1에서 무료 잔류·거부한 페르소나는 가격을 낮춰도 정말로 안 살 수 있으며, 반대로 품질이 입증되면 더 비싼 일회성 팩을 살 수도 있고, 보상형 광고에 즉각 반감을 느끼고 앱을 삭제(`churn_brand_damage`)할 수도 있다.

## 비교 대상 수익모델 5종
1. `free_rewarded_ad`: {ad_spec}
2. `micro_credit`: {micro_label} ({micro_price:,}원)
3. `subscription`: 월 {base_mo:,}원 / 연 {base_yr:,}원 (자동 갱신)
4. `lifetime`: 평생 1회 구매 {base_lt:,}원
5. `free_only` / `reject`: 무료 범위만으로 충분하거나 아예 사용하지 않음

## 가격 탄력성 3단 사다리 (각 단계별 `buy | maybe | no` 판정)
- `wtp_low` ({price_ladder['low']['label']}): 월 {price_ladder['low']['monthly_krw']:,}원 / 연 {price_ladder['low']['yearly_krw']:,}원 / 평생 {price_ladder['low']['lifetime_krw']:,}원
- `wtp_base` ({price_ladder['base']['label']}): 월 {base_mo:,}원 / 연 {base_yr:,}원 / 평생 {base_lt:,}원
- `wtp_high` ({price_ladder['high']['label']}): 월 {price_ladder['high']['monthly_krw']:,}원 / 연 {price_ladder['high']['yearly_krw']:,}원 / 평생 {price_ladder['high']['lifetime_krw']:,}원

각 페르소나의 `idx`와 `uuid`를 원본 슬라이스 그대로 유지해 `judgments/ladder_batch{{i}}.jsonl`로 저장한다.
"""
    (out_dir / "ladder_prompt.md").write_text(prompt_md, encoding="utf-8")
    print(f"Stage 2 ladder prepared: {len(enriched)} personas across {len(slice_files)} slice(s) -> {out_dir}")
    return 0


def cmd_aggregate(args: argparse.Namespace) -> int:
    personas = load_jsonl(args.personas)
    by_idx = {int(p["idx"]): p for p in personas}
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    base_map = load_judgment_glob(args.baseline_judgments, prefix=args.baseline_pass)
    ladder_map = load_judgment_glob(args.ladder_judgments, prefix="ladder")

    target_idxs = [int(i) for i in spec.get("target_idxs") or sorted(ladder_map.keys())]
    errors: List[str] = []
    id_violations: List[str] = []

    valid_rows: List[Dict[str, Any]] = []
    for idx in target_idxs:
        if idx not in ladder_map:
            errors.append(f"missing ladder judgment for idx={idx}")
            continue
        r = ladder_map[idx]
        if idx not in by_idx:
            id_violations.append(f"unknown idx={idx}")
            continue
        exp_uuid = str(by_idx[idx].get("uuid") or "")
        if exp_uuid and str(r.get("uuid") or "") != exp_uuid:
            id_violations.append(f"idx={idx} uuid mismatch (got={r.get('uuid')}, expected={exp_uuid})")
            continue
        if r.get("preferred_model") not in VALID_MODELS:
            errors.append(f"idx={idx}: invalid preferred_model={r.get('preferred_model')}")
            continue
        for k in ("wtp_low", "wtp_base", "wtp_high"):
            if r.get(k) not in VALID_ELASTICITY:
                errors.append(f"idx={idx}: invalid {k}={r.get(k)}")
        if r.get("ad_reaction") not in VALID_AD_REACTION:
            errors.append(f"idx={idx}: invalid ad_reaction={r.get('ad_reaction')}")
        if r.get("refusal_type") not in VALID_REFUSAL_TYPE:
            errors.append(f"idx={idx}: invalid refusal_type={r.get('refusal_type')}")
        valid_rows.append(r)

    n = len(valid_rows)
    if n == 0:
        raise SystemExit(f"No valid ladder rows found. Errors: {errors[:5]}")

    model_counts = Counter(r["preferred_model"] for r in valid_rows)
    ad_counts = Counter(r["ad_reaction"] for r in valid_rows)
    refusal_counts = Counter(r["refusal_type"] for r in valid_rows)

    pl = spec["price_ladder"]
    elasticity = {}
    for tier in ("low", "base", "high"):
        buy_n = sum(1 for r in valid_rows if r.get(f"wtp_{tier}") == "buy")
        maybe_n = sum(1 for r in valid_rows if r.get(f"wtp_{tier}") == "maybe")
        lt_price = pl[tier]["lifetime_krw"]
        elasticity[tier] = {
            "label": pl[tier]["label"],
            "lifetime_krw": lt_price,
            "buy_n": buy_n,
            "buy_pct": round(buy_n / n * 100, 1),
            "buy_maybe_pct": round((buy_n + maybe_n) / n * 100, 1),
            "implied_rev_per_100_krw": round((buy_n / n) * 100 * lt_price),
        }

    # Implied 12-month revenue index per 100 evaluated personas by monetization model
    ad_cfg = spec["rewarded_ad"]
    ad_annual_per_user = (ad_cfg["ecpm_krw"] / 1000.0) * ad_cfg["assumed_ads_per_month"] * 12.0
    ad_accept_n = ad_counts["accept_and_share"] + ad_counts["accept_only"]
    ad_damage_pct = round(ad_counts["churn_brand_damage"] / n * 100, 1)
    ad_viral_pct = round(ad_counts["accept_and_share"] / n * 100, 1)

    model_rev_100 = {
        "free_rewarded_ad": round((ad_accept_n / n) * 100 * ad_annual_per_user),
        "micro_credit": round((model_counts["micro_credit"] / n) * 100 * spec["micro_credit"]["krw"] * 1.5),
        "subscription": round((model_counts["subscription"] / n) * 100 * pl["base"]["yearly_krw"] * 0.7),
        "lifetime": round((model_counts["lifetime"] / n) * 100 * pl["base"]["lifetime_krw"]),
    }

    # Exact McNemar comparing Stage 1 paid vs Stage 2 cash-paying (micro_credit + subscription + lifetime)
    b_01, c_10 = 0, 0
    for r in valid_rows:
        idx = int(r["idx"])
        s1_paid = _is_stage1_paid(base_map.get(idx, {}))
        s2_paid = r["preferred_model"] in {"micro_credit", "subscription", "lifetime"}
        if not s1_paid and s2_paid:
            b_01 += 1
        elif s1_paid and not s2_paid:
            c_10 += 1
    mcnemar_p = exact_mcnemar_two_sided(b_01, c_10)

    # Deterministic primary model recommendation
    cash_models = {k: model_counts[k] for k in ("lifetime", "subscription", "micro_credit")}
    top_cash = max(cash_models, key=lambda k: (model_rev_100[k], cash_models[k]))
    free_paradox_pct = round(refusal_counts["free_limit_paradox"] / n * 100, 1)
    if ad_viral_pct >= 25.0 and ad_damage_pct <= 20.0 and model_counts["free_rewarded_ad"] >= max(cash_models.values()):
        rec = "rewarded_ad_viral_hybrid"
    elif ad_damage_pct >= 35.0:
        rec = f"{top_cash}_no_ads"
    elif model_rev_100["lifetime"] >= max(model_rev_100["subscription"], model_rev_100["micro_credit"]):
        rec = "lifetime_primary_with_micro_credit"
    else:
        rec = f"{top_cash}_primary"

    # Stage 3 IDI priority targets (free_limit_paradox, churn_brand_damage, structural_ceiling)
    idi_targets: List[int] = []
    for target_refusal in ("free_limit_paradox", "quality_unproven", "subscription_fatigue", "structural_ceiling"):
        for r in valid_rows:
            if r["refusal_type"] == target_refusal and int(r["idx"]) not in idi_targets:
                idi_targets.append(int(r["idx"]))
                break

    gate = "PASS" if (len(id_violations) == 0 and len(errors) == 0) else "FAIL"
    report = {
        "aggregated_at": _now(),
        "epistemic_label": "합성 응답 · 검증 전 가설 (Stage 2 Monetization Ladder)",
        "gate": gate,
        "valid_n": n,
        "expected_n": len(target_idxs),
        "id_violation_count": len(id_violations),
        "id_violations": id_violations,
        "error_count": len(errors),
        "errors": errors,
        "model_distribution": {k: {"n": model_counts[k], "pct": round(model_counts[k] / n * 100, 1)} for k in sorted(VALID_MODELS)},
        "price_elasticity": elasticity,
        "ad_diagnostics": {
            "counts": dict(ad_counts),
            "viral_share_pct": ad_viral_pct,
            "brand_damage_churn_pct": ad_damage_pct,
            "safe_for_rewarded_ads": ad_damage_pct < 25.0 and ad_viral_pct >= 15.0,
        },
        "refusal_diagnostics": {
            "counts": dict(refusal_counts),
            "free_limit_paradox_pct": free_paradox_pct,
        },
        "implied_12m_revenue_per_100_krw": model_rev_100,
        "vs_stage1_cash_mcnemar": {
            "upgraded_0_to_1": b_01,
            "downgraded_1_to_0": c_10,
            "exact_two_sided_p": mcnemar_p,
        },
        "recommended_monetization_track": rec,
        "stage3_idi_recommended_idxs": idi_targets,
    }

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "ladder_aggregate.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    md = [
        f"# Stage 2 가격 탄력성 · 수익모델 비교 요약 ({spec.get('product_name')})",
        "",
        "> **합성 응답 · 검증 전 가설** — 실제 결제 전환·광고 eCPM은 출시 후 실측 필요.",
        "",
        f"- **게이트**: `{gate}` (유효 {n}/{len(target_idxs)}, UUID 위반 {len(id_violations)}건)",
        f"- **권장 수익화 트랙**: `{rec}`",
        f"- **Stage 1 대비 현금 결제 변화 (Exact McNemar)**: +{b_01} / -{c_10} (`p={mcnemar_p}`)",
        f"- **보상형 광고 진단**: 추천·바이럴 {ad_viral_pct}% vs 브랜드 훼손 이탈 {ad_damage_pct}% (`안전={report['ad_diagnostics']['safe_for_rewarded_ads']}`)",
        f"- **무료 한도 역설 비율**: {free_paradox_pct}%",
        f"- **Stage 3 IDI 우선 대상 idx**: `{','.join(map(str, idi_targets))}`",
        "",
        "## 가격 탄력성 사다리",
        "| 가격 단계 | 평생권 기준가 | 구매 의향(buy) | 100명당 추정 매출 지수(원) |",
        "|---|---:|---:|---:|",
    ]
    for tier in ("low", "base", "high"):
        e = elasticity[tier]
        md.append(f"| {e['label']} | {e['lifetime_krw']:,}원 | {e['buy_n']}명 ({e['buy_pct']}%) | {e['implied_rev_per_100_krw']:,}원 |")

    md += [
        "",
        "## 수익모델별 선호 분포",
        "| 모델 | 인원 | 비중 | 100명당 12개월 추정 지수(원) |",
        "|---|---:|---:|---:|",
    ]
    for k in ("free_rewarded_ad", "micro_credit", "subscription", "lifetime", "free_only", "reject"):
        md.append(f"| `{k}` | {model_counts[k]}명 | {round(model_counts[k]/n*100,1)}% | {model_rev_100.get(k, 0):,}원 |")

    (out_dir / "ladder_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Stage 2 ladder aggregated: gate={gate}, rec={rec}, McNemar p={mcnemar_p}, idi_idxs={idi_targets}")
    return 0 if gate == "PASS" else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="Stage 2 Monetization Elasticity & Model-Fit Ladder")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("prepare")
    p1.add_argument("--personas", required=True)
    p1.add_argument("--baseline-judgments", required=True)
    p1.add_argument("--baseline-pass", default="pass2")
    p1.add_argument("--config", default="")
    p1.add_argument("--scope", choices=("active_only", "all"), default="active_only")
    p1.add_argument("--batch-size", type=int, default=25)
    p1.add_argument("--out", required=True)
    p1.set_defaults(fn=cmd_prepare)

    p2 = sub.add_parser("aggregate")
    p2.add_argument("--personas", required=True)
    p2.add_argument("--baseline-judgments", required=True)
    p2.add_argument("--baseline-pass", default="pass2")
    p2.add_argument("--ladder-judgments", required=True)
    p2.add_argument("--spec", required=True)
    p2.add_argument("--out", required=True)
    p2.set_defaults(fn=cmd_aggregate)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
