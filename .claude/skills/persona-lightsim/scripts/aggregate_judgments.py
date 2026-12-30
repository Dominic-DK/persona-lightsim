#!/usr/bin/env python3
"""배치 판정 결과의 검증 + 결정적 집계 + 서브그룹 분포 분석 + 함정 4종 방어 v2.

MarketFitLab 'Agreement is not fidelity' 원칙을 코드 게이트로 강제한다:
1. 스키마 유효성 + UUID/idx 실물 조인 검증 (함정 #3: 페르소나 ID 날조 차단)
2. 전체 평균이 아닌 서브그룹 분포 교차표 자동 산출 (함정 #2: 평균 vs 분포, 55+ vs <55 등 심슨 역설 자동 경보)
3. 응답 간 구문/어휘 수렴도 결정론 측정 (함정 #4: 모델 수렴 vs 공통 경험 경보)
4. 사전 봉인 가설 기각 기준(`--hypotheses`) 결정론 평가 — 출력은 항상 '합성 응답 · 검증 전 가설'로 표기
5. 2차 패스 재주입용 중립 여론 요약(유도 표현 배제) 생성

하위 호환: 기존 `--judgments --pass-name --out --expected-n` 인자 그대로 동작한다.
표준 라이브러리만 사용.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
import os
import re
from collections import Counter, defaultdict
from itertools import combinations
from typing import Any, Dict, List, Optional, Tuple

VALID_ADOPTION = {"yes", "maybe", "no"}
VALID_PAYMENT = {"lifetime", "monthly", "free_ads", "paid", "freemium", "none"}
PAID_INTENT_MODELS = {"lifetime", "monthly", "paid"}
REQUIRED = ["idx", "adoption", "payment", "reason", "segment"]

CAPITAL_PROVINCES = {"서울", "경기", "인천", "서울특별시", "경기도", "인천광역시"}
TOKEN_RE = re.compile(r"[가-힣a-zA-Z0-9]{2,}")


def _age_band(age: Any) -> str:
    if age is None:
        return "unknown"
    try:
        a = int(age)
    except (ValueError, TypeError):
        return "unknown"
    if a < 35:
        return "<35"
    if a < 55:
        return "35-54"
    return "55+"


def _region_tier(province: Any) -> str:
    p = str(province or "").strip()
    if not p:
        return "unknown"
    return "수도권" if p in CAPITAL_PROVINCES else "비수도권"


def load_personas_index(personas_path: Optional[str]) -> Tuple[Dict[int, Dict[str, Any]], Dict[str, Dict[str, Any]]]:
    by_idx: Dict[int, Dict[str, Any]] = {}
    by_uuid: Dict[str, Dict[str, Any]] = {}
    if not personas_path or not os.path.exists(personas_path):
        return by_idx, by_uuid
    with open(personas_path, encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            idx = r.get("idx", i)
            r["idx"] = idx
            by_idx[int(idx)] = r
            if r.get("uuid"):
                by_uuid[str(r["uuid"])] = r
    return by_idx, by_uuid


def load_judgments(
    judgments_dir: str,
    pass_name: str,
    personas_by_idx: Dict[int, Dict[str, Any]],
    personas_by_uuid: Dict[str, Dict[str, Any]],
    require_uuid: bool = True,
) -> Tuple[List[Dict[str, Any]], List[str], List[str], List[str], List[str]]:
    rows: List[Dict[str, Any]] = []
    errors: List[str] = []
    id_violations: List[str] = []
    duplicate_violations: List[str] = []
    files = sorted(glob.glob(os.path.join(judgments_dir, f"{pass_name}_*.jsonl")))
    seen_idxs: Dict[int, str] = {}
    seen_uuids: Dict[str, str] = {}

    for path in files:
        base_fn = os.path.basename(path)
        for ln, line in enumerate(open(path, encoding="utf-8"), 1):
            line = line.strip()
            if not line:
                continue
            loc = f"{base_fn}:{ln}"
            try:
                r = json.loads(line)
            except json.JSONDecodeError as e:
                errors.append(f"{loc} JSON 파싱 실패: {e}")
                continue

            # persona_idx 별칭 호환
            if "idx" not in r and "persona_idx" in r:
                r["idx"] = r["persona_idx"]

            problems = [f for f in REQUIRED if f not in r]
            if r.get("adoption") not in VALID_ADOPTION:
                problems.append(f"adoption={r.get('adoption')}")
            if r.get("payment") not in VALID_PAYMENT:
                problems.append(f"payment={r.get('payment')}")
            if r.get("adoption") == "no" and r.get("payment") != "none":
                problems.append("no인데 payment!=none")

            if "idx" in r:
                try:
                    idx_val = int(r["idx"])
                    r["idx"] = idx_val
                except (ValueError, TypeError):
                    problems.append(f"idx non-int={r.get('idx')}")
                    idx_val = None
            else:
                idx_val = None

            uuid_str = str(r.get("uuid") or "").strip()

            if idx_val is not None:
                if idx_val in seen_idxs:
                    msg = f"{loc} 중복 idx={idx_val} (최초 출현={seen_idxs[idx_val]})"
                    duplicate_violations.append(msg)
                    id_violations.append(msg)
                    problems.append(f"duplicate_idx={idx_val}")

                if personas_by_idx and idx_val not in personas_by_idx:
                    msg = f"{loc} 존재하지 않는 idx={idx_val} (ID 날조 의심)"
                    id_violations.append(msg)
                    problems.append("fabricated_idx")
                else:
                    expected_uuid = str(personas_by_idx[idx_val].get("uuid") or "").strip() if personas_by_idx else ""
                    if not uuid_str:
                        if require_uuid or expected_uuid:
                            msg = f"{loc} idx={idx_val} uuid 누락 (expected={expected_uuid or 'non-empty uuid'})"
                            id_violations.append(msg)
                            problems.append("missing_uuid")
                    else:
                        r["uuid"] = uuid_str
                        if expected_uuid and uuid_str != expected_uuid:
                            msg = (
                                f"{loc} idx={idx_val} uuid 불일치 "
                                f"(got={uuid_str}, expected={expected_uuid})"
                            )
                            id_violations.append(msg)
                            problems.append("uuid_mismatch")
                        elif not personas_by_idx and personas_by_uuid and uuid_str not in personas_by_uuid:
                            msg = f"{loc} 존재하지 않는 uuid={uuid_str}"
                            id_violations.append(msg)
                            problems.append("fabricated_uuid")
            elif not uuid_str and require_uuid:
                msg = f"{loc} idx 및 uuid 누락"
                id_violations.append(msg)
                problems.append("missing_uuid")

            if uuid_str:
                if uuid_str in seen_uuids:
                    msg = f"{loc} 중복 uuid={uuid_str} (최초 출현={seen_uuids[uuid_str]})"
                    duplicate_violations.append(msg)
                    id_violations.append(msg)
                    problems.append(f"duplicate_uuid={uuid_str}")

            if problems:
                errors.append(f"{loc} {problems}")
                continue

            if idx_val is not None:
                seen_idxs[idx_val] = loc
            if uuid_str:
                seen_uuids[uuid_str] = loc
            rows.append(r)
    return rows, errors, id_violations, duplicate_violations, files


def _extract_tokens(text: str) -> set:
    return set(TOKEN_RE.findall(str(text or "").lower()))


def compute_convergence(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """함정 #4 방어: 응답 텍스트 간 어휘 중복·모델 수렴도 결정론 계산."""
    reasons = [str(r.get("reason") or "").strip() for r in rows if r.get("reason")]
    if len(reasons) < 2:
        return {"mean_jaccard": 0.0, "max_jaccard": 0.0, "repeated_3grams": [], "warning": False}

    token_sets = [_extract_tokens(t) for t in reasons]
    # 표본이 크면 최대 120명 균등 슬라이스로 O(n^2) 상한 통제
    step = max(1, len(token_sets) // 120)
    sampled_sets = token_sets[::step]
    sims: List[float] = []
    for a, b in combinations(sampled_sets, 2):
        union = a | b
        if union:
            sims.append(len(a & b) / len(union))

    # 3-gram 반복 문구 탐지 (응답자 30% 이상에서 동일 3-gram 출현 시 모델 수렴 신호)
    ngram_doc_freq: Counter = Counter()
    for t in reasons:
        words = TOKEN_RE.findall(t.lower())
        doc_ngrams = {" ".join(words[i : i + 3]) for i in range(max(0, len(words) - 2))}
        for ng in doc_ngrams:
            ngram_doc_freq[ng] += 1

    n_docs = len(reasons)
    repeated = [
        {"phrase": ng, "count": c, "pct": round(c / n_docs * 100, 1)}
        for ng, c in ngram_doc_freq.most_common(10)
        if c >= max(3, int(n_docs * 0.25))
    ]
    mean_j = round(sum(sims) / max(len(sims), 1), 4)
    max_j = round(max(sims) if sims else 0.0, 4)
    warning = mean_j >= 0.32 or any(item["pct"] >= 45.0 for item in repeated)
    return {
        "mean_jaccard": mean_j,
        "max_jaccard": max_j,
        "repeated_3grams": repeated,
        "warning": warning,
        "note": (
            "모델 수렴 경고: 합성 응답자 다수가 유사 표현을 반복했습니다. 실제 인터뷰로 공통 경험인지 모델 버릇인지 구분하세요."
            if warning
            else "어휘 다양성 정상 범위"
        ),
    }


def _subgroup_stats(group_rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    n = len(group_rows)
    ad = Counter(r["adoption"] for r in group_rows)
    pay = Counter(r["payment"] for r in group_rows)
    yes_rate = round(ad.get("yes", 0) / max(n, 1), 4)
    yes_maybe_rate = round((ad.get("yes", 0) + ad.get("maybe", 0)) / max(n, 1), 4)

    # 선택적 커스텀 정량 지표 (예: delegation_score 1-5, preferred_solution, awareness)
    scores = [
        float(r["score"])
        for r in group_rows
        if r.get("score") is not None and str(r.get("score")).strip() != ""
    ]
    choices = Counter(str(r["preferred_solution"]) for r in group_rows if r.get("preferred_solution"))
    awareness = Counter(str(r["awareness"]) for r in group_rows if r.get("awareness"))

    out: Dict[str, Any] = {
        "n": n,
        "adoption": dict(ad),
        "payment": dict(pay),
        "yes_rate": yes_rate,
        "yes_maybe_rate": yes_maybe_rate,
    }
    if scores:
        out["score_mean"] = round(sum(scores) / len(scores), 2)
    if choices:
        out["preferred_solution"] = dict(choices.most_common())
    if awareness:
        out["awareness"] = dict(awareness.most_common())
    return out


def compute_subgroup_breakdowns(
    rows: List[Dict[str, Any]],
    personas_by_idx: Dict[int, Dict[str, Any]],
) -> Tuple[Dict[str, Dict[str, Any]], List[Dict[str, Any]]]:
    """함정 #2 방어: 연령·성별·권역·할당세그먼트별 분포 교차표 + 심슨 역설 분기 경보."""
    axes = ["age_band", "sex", "region_tier", "quota_segment", "education_level"]
    grouped: Dict[str, Dict[str, List[Dict[str, Any]]]] = {a: defaultdict(list) for a in axes}

    for r in rows:
        p = personas_by_idx.get(r["idx"], {})
        meta = {
            "age_band": _age_band(r.get("age", p.get("age"))),
            "sex": str(r.get("sex", p.get("sex") or "unknown")),
            "region_tier": _region_tier(r.get("province", p.get("province"))),
            "quota_segment": str(r.get("quota_segment", p.get("quota_segment") or r.get("segment") or "unknown")),
            "education_level": str(r.get("education_level", p.get("education_level") or "unknown")),
        }
        for ax in axes:
            grouped[ax][meta[ax]].append(r)

    breakdowns: Dict[str, Dict[str, Any]] = {}
    alerts: List[Dict[str, Any]] = []

    for ax, buckets in grouped.items():
        # 전부 unknown이면 축 제외
        valid_keys = [k for k in buckets if k != "unknown"]
        if len(valid_keys) < 2:
            continue
        ax_summary = {k: _subgroup_stats(v) for k, v in sorted(buckets.items())}
        breakdowns[ax] = ax_summary

        # 표본 >= 3인 버킷 간 yes_maybe_rate 또는 score_mean 분기 자동 탐지
        eligible = [(k, s) for k, s in ax_summary.items() if k != "unknown" and s["n"] >= 3]
        if len(eligible) >= 2:
            hi = max(eligible, key=lambda x: x[1]["yes_maybe_rate"])
            lo = min(eligible, key=lambda x: x[1]["yes_maybe_rate"])
            gap = round((hi[1]["yes_maybe_rate"] - lo[1]["yes_maybe_rate"]) * 100, 1)
            if gap >= 20.0:
                alerts.append(
                    {
                        "axis": ax,
                        "metric": "yes_maybe_rate",
                        "high_group": f"{hi[0]} ({hi[1]['yes_maybe_rate']*100:.1f}%, n={hi[1]['n']})",
                        "low_group": f"{lo[0]} ({lo[1]['yes_maybe_rate']*100:.1f}%, n={lo[1]['n']})",
                        "gap_pct_pt": gap,
                        "message": f"[분포 분기 경보] {ax} 축에서 {hi[0]} vs {lo[0]} 격차가 {gap}%p — 전체 평균만 보면 왜곡됩니다.",
                    }
                )
            scored = [(k, s) for k, s in eligible if "score_mean" in s]
            if len(scored) >= 2:
                hi_s = max(scored, key=lambda x: x[1]["score_mean"])
                lo_s = min(scored, key=lambda x: x[1]["score_mean"])
                sgap = round(hi_s[1]["score_mean"] - lo_s[1]["score_mean"], 2)
                if sgap >= 0.8:
                    alerts.append(
                        {
                            "axis": ax,
                            "metric": "score_mean",
                            "high_group": f"{hi_s[0]} (평균 {hi_s[1]['score_mean']}, n={hi_s[1]['n']})",
                            "low_group": f"{lo_s[0]} (평균 {lo_s[1]['score_mean']}, n={lo_s[1]['n']})",
                            "gap": sgap,
                            "message": f"[평균 착시 경보] {ax} 축 점수 평균 격차 {sgap} ({hi_s[0]} vs {lo_s[0]}) — 하위 집단별 분리 검토 필수.",
                        }
                    )

    return breakdowns, alerts


def evaluate_hypotheses(
    hypotheses_path: Optional[str],
    rows: List[Dict[str, Any]],
    personas_by_idx: Dict[int, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """사전 봉인된 가설 기각 기준을 결정론으로 평가한다 (신호일 뿐 확정이 아님)."""
    if not hypotheses_path or not os.path.exists(hypotheses_path):
        return []
    doc = json.load(open(hypotheses_path, encoding="utf-8"))
    hyps = doc.get("hypotheses") if isinstance(doc, dict) else doc
    results: List[Dict[str, Any]] = []

    for h in hyps:
        hid = h.get("id", "H?")
        statement = h.get("statement", "")
        rule = h.get("metric_rule") or {}
        target_group = rule.get("stakeholder_group")
        target_quota = rule.get("quota_segment")

        subset = []
        for r in rows:
            p = personas_by_idx.get(r["idx"], {})
            if target_group and p.get("stakeholder_group") != target_group and r.get("stakeholder_group") != target_group:
                continue
            if target_quota and p.get("quota_segment") != target_quota and r.get("quota_segment") != target_quota:
                continue
            subset.append(r)

        if not subset or not rule.get("type"):
            results.append(
                {
                    "id": hid,
                    "statement": statement,
                    "signal": "MANUAL_OR_QUALITATIVE",
                    "n": len(subset),
                    "falsify_if": h.get("falsify_if", ""),
                    "detail": "정량 자동 규칙 미지정 또는 표본 없음 — IDI/FGI와 함께 판독",
                }
            )
            continue

        rtype = rule["type"]
        val = None
        if rtype == "rate_equals":
            field = rule["field"]
            target_vals = rule["values"] if isinstance(rule["values"], list) else [rule["values"]]
            hits = sum(1 for r in subset if str(r.get(field)) in set(map(str, target_vals)))
            val = round(hits / len(subset), 4)
        elif rtype == "mean_field":
            field = rule["field"]
            nums = [float(r[field]) for r in subset if r.get(field) is not None]
            val = round(sum(nums) / max(len(nums), 1), 3) if nums else None

        op = rule.get("falsify_op", "<")
        thr = float(rule.get("falsify_threshold", 0.5))
        triggered = False
        if val is not None:
            if op == "<":
                triggered = val < thr
            elif op == "<=":
                triggered = val <= thr
            elif op == ">":
                triggered = val > thr
            elif op == ">=":
                triggered = val >= thr

        signal = "COUNTER_SIGNAL" if triggered else "SUPPORT_SIGNAL"
        # 서브그룹 중 하나라도 강하게 반대하면 CONDITIONAL_SIGNAL
        if signal == "SUPPORT_SIGNAL" and rule.get("subgroup_guard_axis"):
            ax = rule["subgroup_guard_axis"]
            bks, _ = compute_subgroup_breakdowns(subset, personas_by_idx)
            for gname, gstat in bks.get(ax, {}).items():
                if gstat["n"] >= 3 and gstat.get("yes_maybe_rate", 1.0) < 0.25:
                    signal = "CONDITIONAL_SIGNAL"
                    break

        results.append(
            {
                "id": hid,
                "statement": statement,
                "signal": signal,
                "observed_value": val,
                "threshold": f"{op} {thr}",
                "n": len(subset),
                "falsify_if": h.get("falsify_if", ""),
                "epistemic_label": "합성 응답 신호 · 검증 전 가설",
            }
        )
    return results


def aggregate(
    rows: List[Dict[str, Any]],
    personas_by_idx: Dict[int, Dict[str, Any]],
) -> Dict[str, Any]:
    n = len(rows)
    adoption = Counter(r["adoption"] for r in rows)
    payment = Counter(r["payment"] for r in rows)
    segment = Counter(r["segment"] for r in rows)
    objections = Counter(
        str(r["objection"]).strip()
        for r in rows
        if r.get("objection") and str(r.get("objection")).lower() != "null"
    )
    scores = [float(r["score"]) for r in rows if r.get("score") is not None]
    choices = Counter(str(r["preferred_solution"]) for r in rows if r.get("preferred_solution"))
    awareness = Counter(str(r["awareness"]) for r in rows if r.get("awareness"))

    subgroups, divergence_alerts = compute_subgroup_breakdowns(rows, personas_by_idx)
    convergence = compute_convergence(rows)
    yes_rate = round(adoption.get("yes", 0) / max(n, 1), 4)
    yes_maybe_rate = round((adoption.get("yes", 0) + adoption.get("maybe", 0)) / max(n, 1), 4)
    paid_intent_n = sum(payment.get(m, 0) for m in PAID_INTENT_MODELS)
    paid_intent_rate = round(paid_intent_n / max(n, 1), 4)

    result: Dict[str, Any] = {
        "epistemic_banner": "합성 응답 · 검증 전 가설 (실제 사용자 조사로 확인 필요)",
        "n": n,
        "adoption": dict(adoption.most_common()),
        "payment": dict(payment.most_common()),
        "intent_vs_real_conversion": {
            "synthetic_stated_intent": {
                "adoption_yes_rate": yes_rate,
                "adoption_yes_maybe_rate": yes_maybe_rate,
                "paid_intent_n": paid_intent_n,
                "paid_intent_rate": paid_intent_rate,
                "paid_intent_models_counted": sorted(PAID_INTENT_MODELS),
            },
            "observed_real_conversion": {
                "status": "UNMEASURED",
                "actual_adoption_rate": None,
                "actual_purchase_rate": None,
                "sample_n": None,
                "source": None,
            },
            "separation_rule": (
                "합성 진술 채택·지불 의향(synthetic stated intent)은 실제 시장 구매율(observed real purchase rate)과 "
                "절대 동일시하거나 합산하지 않으며, 실측 전까지 실제 구매율은 null(UNMEASURED)로 분리 기록한다."
            ),
        },
        "segments_top": segment.most_common(12),
        "objections_top": objections.most_common(10),
        "subgroups": subgroups,
        "divergence_alerts": divergence_alerts,
        "convergence": convergence,
    }
    if scores:
        result["score_mean"] = round(sum(scores) / len(scores), 2)
    if choices:
        result["preferred_solution"] = dict(choices.most_common())
    if awareness:
        result["awareness"] = dict(awareness.most_common())

    shifts = Counter(r["opinion_shift"] for r in rows if "opinion_shift" in r)
    if shifts:
        result["opinion_shift"] = dict(shifts.most_common())
        changed = sum(c for k, c in shifts.items() if k != "none")
        result["shift_rate"] = round(changed / max(n, 1), 4)
    return result


def opinion_summary_md(agg: Dict[str, Any]) -> str:
    """2차 패스 재주입용 중립 여론 요약 — 유도 표현 없이 분포와 양측 논거를 병기."""
    n = agg["n"]

    def pct(c: int) -> str:
        return f"{c} ({c / max(n, 1) * 100:.0f}%)"

    lines = [
        f"## 1차 반응 분포 요약 (참여자 {n}명 · 중립 관찰 메모)",
        "",
        "> 주의: 아래는 다른 참여자들의 분포 요약일 뿐 정답이 아니다. 본인 프로필의 생활 맥락과 맞지 않으면 기존 입장을 유지해도 된다.",
        "",
        "채택 의향(합성 진술): " + ", ".join(f"{k}={pct(v)}" for k, v in agg["adoption"].items()),
        "지불 의향(합성 진술 · 실제 구매율 아님): " + ", ".join(f"{k}={pct(v)}" for k, v in agg["payment"].items()),
    ]
    if agg.get("score_mean") is not None:
        lines.append(f"전체 점수 평균: {agg['score_mean']} (단, 하위 집단 분포를 함께 확인할 것)")

    if agg.get("divergence_alerts"):
        lines += ["", "하위 집단별 분포 차이:"]
        for al in agg["divergence_alerts"][:4]:
            lines.append(f"- {al['axis']}: {al['high_group']} vs {al['low_group']}")

    lines += ["", "자주 나온 우려·반대 논거:"]
    for obj, c in agg["objections_top"][:5]:
        lines.append(f"- ({c}명) {obj}")

    lines += ["", "주요 세그먼트 분포:"]
    for seg, c in agg["segments_top"][:6]:
        lines.append(f"- {seg}: {c}명")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(description="배치 판정 검증·집계·서브그룹 분포·함정 탐지 v2")
    ap.add_argument("--judgments", required=True)
    ap.add_argument("--pass-name", default="pass1")
    ap.add_argument("--out", required=True)
    ap.add_argument("--expected-n", type=int, default=None, help="기대 판정 수 (--personas 제공 시 표본 수로 자동 설정)")
    ap.add_argument("--personas", default=None, help="원본 표본 JSONL 경로 (UUID 검증·누락 응답 점검·서브그룹 교차표용)")
    ap.add_argument("--hypotheses", default=None, help="사전 봉인 가설 JSON 경로")
    ap.add_argument(
        "--max-missing-rate",
        type=float,
        default=0.0,
        help="허용 결측·오류 비율 상한 (기본 0.0 = 누락 응답·스키마 오류 0건 강제)",
    )
    ap.add_argument(
        "--allow-legacy-no-uuid",
        action="store_true",
        help="v1 구형 판정 파일 전용: uuid 필드가 없는 행 허용 (기본값은 uuid 필수)",
    )
    args = ap.parse_args()

    by_idx, by_uuid = load_personas_index(args.personas)
    rows, errors, id_violations, duplicate_violations, files = load_judgments(
        args.judgments,
        args.pass_name,
        by_idx,
        by_uuid,
        require_uuid=not args.allow_legacy_no_uuid,
    )
    total_lines = len(rows) + len(errors)
    validity = len(rows) / max(total_lines, 1) if total_lines > 0 else 0.0

    valid_idx_set = {int(r["idx"]) for r in rows if "idx" in r}
    missing_idxs = sorted(set(by_idx.keys()) - valid_idx_set) if by_idx else []
    missing_uuids = [str(by_idx[i].get("uuid") or "") for i in missing_idxs]
    effective_expected_n = args.expected_n if args.expected_n is not None else (len(by_idx) if by_idx else None)

    os.makedirs(args.out, exist_ok=True)
    agg = aggregate(rows, by_idx)
    agg["expected_n"] = effective_expected_n
    agg["validity_rate"] = round(validity, 4)
    agg["error_count"] = len(errors)
    agg["id_violation_count"] = len(id_violations)
    agg["id_violations"] = id_violations
    agg["duplicate_count"] = len(duplicate_violations)
    agg["duplicate_violations"] = duplicate_violations
    agg["missing_count"] = len(missing_idxs)
    agg["missing_idxs"] = missing_idxs
    agg["missing_uuids"] = missing_uuids
    agg["source_files"] = [os.path.basename(f) for f in files]

    if args.hypotheses:
        agg["hypothesis_signals"] = evaluate_hypotheses(args.hypotheses, rows, by_idx)

    with open(os.path.join(args.out, f"{args.pass_name}_aggregate.json"), "w", encoding="utf-8") as f:
        json.dump(agg, f, ensure_ascii=False, indent=2)
    with open(os.path.join(args.out, f"{args.pass_name}_opinion_summary.md"), "w", encoding="utf-8") as f:
        f.write(opinion_summary_md(agg))
    if errors or missing_idxs:
        err_lines = list(errors)
        for mi, mu in zip(missing_idxs, missing_uuids):
            err_lines.append(f"MISSING_RESPONSE idx={mi} uuid={mu}")
        with open(os.path.join(args.out, f"{args.pass_name}_errors.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(err_lines))

    max_miss = max(0.0, float(args.max_missing_rate))
    min_valid_ratio = 1.0 - max_miss
    allowed_missing = int(math.floor((effective_expected_n or 0) * max_miss))
    gate_ok = (
        len(rows) > 0
        and validity >= min_valid_ratio
        and len(id_violations) == 0
        and len(duplicate_violations) == 0
        and len(missing_idxs) <= allowed_missing
        and (effective_expected_n is None or len(rows) >= math.ceil(effective_expected_n * min_valid_ratio))
    )
    print(
        f"{args.pass_name}: valid={len(rows)}/{total_lines} ({validity*100:.1f}%), "
        f"expected={effective_expected_n}, missing={len(missing_idxs)}, "
        f"duplicates={len(duplicate_violations)}, errors={len(errors)}, "
        f"id_violations={len(id_violations)}, "
        f"divergence_alerts={len(agg['divergence_alerts'])}, "
        f"convergence_warn={agg['convergence']['warning']}, "
        f"gate={'PASS' if gate_ok else 'FAIL'}"
    )
    print(f"adoption: {agg['adoption']}")
    print(f"payment: {agg['payment']}")
    if agg["divergence_alerts"]:
        for al in agg["divergence_alerts"]:
            print("  " + al["message"])
    raise SystemExit(0 if gate_ok else 1)


if __name__ == "__main__":
    main()
