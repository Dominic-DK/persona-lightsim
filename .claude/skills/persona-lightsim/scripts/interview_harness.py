#!/usr/bin/env python3
"""Decision-based Synthetic Research Harness — IDI · FGI · Anti-Trap 6-Gate · Interactive Board.

MarketFitLab '대한민국 퍼소나 데이터셋으로 사용자 조사하기 v1.1' 방법론을
결정론적 로컬 실행 엔진으로 구현한 통합 CLI다. 외부 유료 API·백그라운드 데몬 없이
표준 라이브러리만으로 동작한다.

서브커맨드:
  init-study    결정·가설·이해관계자·할당·가이드·팩트체크 작업공간 스캐폴드 생성
  lint-guide    질문지/인터뷰 가이드 4대 원칙(최근경험/해법후반+대안/비유도/기각선) 린트
  prepare-idi   표본 JSONL에서 격리된 1인 1패킷 IDI 도시에(.json/.md) 생성
  prepare-fgi   4-8인 표적 집단 면접(FGI) 패널·진행 가이드·사전/사후 입장 폼 생성
  audit         합성 리서치 6-게이트 결정론 함정 감사 (UUID·근거·분포·수렴·괴리·팩트체크)
  render-board  오프라인 인터랙티브 HTML 리서치 커맨드 보드(research_board.html) 생성
  detect-local  실행 중인 로컬 LLM(LM Studio/llama-server/Ollama) 자동 탐색
  run-survey    로컬 LLM으로 배치 설문 판정 실행 (선택적 로컬 모드)
  run-idi       로컬 LLM으로 1인 1격리 다중 턴 IDI 자동 실행 (선택적 로컬 모드)
  live-idi      터미널에서 네모트론 페르소나와 직접 대화하는 로컬 라이브 IDI
  run-fgi       로컬 LLM으로 5라운드 FGI 세션 자동 실행 (선택적 로컬 모드)
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime, timezone
from itertools import combinations
from typing import Any, Dict, List, Optional, Tuple

TOKEN_RE = re.compile(r"[가-힣a-zA-Z0-9]{2,}")

# 유도 질문 / 확증 편향 패턴 (MarketFitLab 슬라이드 33, 44 반영)
LEADING_PATTERNS = [
    (re.compile(r"동의하시|공감하시|맞다고 생각하시"), "동의 유도형 질문 — 반박 여지가 있는 중립 표현으로 교체 필요"),
    (re.compile(r"당연히|분명히|훨씬 편하|훨씬 좋|혁신적|최고의"), "가치 편향 형용사/부사 포함 — 중립 사실 묘사로 수정 필요"),
    (re.compile(r"하지 않나요\?|않으신가요\?|그렇지 않나요\?"), "부가의문문 유도 — 열린 질문('어떻게 느끼셨나요?')으로 전환 필요"),
    (re.compile(r"다른 (시민|사람|사용자|고객)들(은|이).{0,30}(라고|한다는데|말했는데)"), "타 집단 발언 사전 주입 — 상대 집단 발언을 먼저 보여주면 100% 동조 함정 발생"),
]

EXPERIENCE_MARKERS = re.compile(
    r"마지막으로|최근|처음.*알게|가장 최근|언제|어디서|기억나|경험|그날|당시|실제로.*했을"
)

VALID_FACT_STATUSES = {"확인됨", "부분 확인", "확인 불가", "불일치"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_jsonl(path: str) -> List[Dict[str, Any]]:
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


def _write_json(path: str, data: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# 1. init-study
# ---------------------------------------------------------------------------
def cmd_init_study(args: argparse.Namespace) -> int:
    study_dir = os.path.abspath(args.study_dir)
    for sub in ("personas", "slices", "judgments", "aggregate", "idi/packets", "idi/transcripts", "fgi/sessions", "fgi/transcripts", "audit"):
        os.makedirs(os.path.join(study_dir, sub), exist_ok=True)

    decision = {
        "study_id": args.study_id,
        "created_at": _now(),
        "epistemic_label": "합성 응답 · 검증 전 가설",
        "decision_question": args.decision or "내려야 할 구체적 의사결정 문장 (예: 1단계에서 X 기능을 먼저 만들 것인가?)",
        "decision_owner": args.owner or "프로덕트/정책 담당자",
        "changeable_scope": ["1단계 기능 범위", "예산·리소스 배분", "채널·온보딩 전략"],
        "before_decision": args.decision or "조사 전 초기 결정안",
        "after_decision_candidate": "",
        "decision_changes": [],
        "conversion_separation_ledger": {
            "synthetic_stated_intent": {
                "adoption_yes_pct": None,
                "paid_intent_pct": None,
                "note": "합성 페르소나 진술 의향 신호 (실제 시장 구매 전환율 아님)",
            },
            "observed_real_conversion": {
                "status": "UNMEASURED",
                "actual_signup_rate_pct": None,
                "actual_purchase_rate_pct": None,
                "sample_n": None,
                "channel_or_experiment": None,
                "measured_at": None,
            },
        },
        "next_real_validations": [],
    }

    hypotheses = {
        "study_id": args.study_id,
        "sealed_at": _now(),
        "hypotheses": [
            {
                "id": "H1",
                "statement": "대상 사용자는 문제 상황과 필요한 절차를 사전에 인지하고 있다.",
                "target_group": "primary",
                "survey_question_id": "Q1",
                "idi_probe_id": "P1",
                "falsify_if": "사전 인지 응답이 50% 미만이면 가설 기각 신호",
                "metric_rule": {
                    "type": "rate_equals",
                    "field": "adoption",
                    "values": ["yes"],
                    "falsify_op": "<",
                    "falsify_threshold": 0.5,
                    "subgroup_guard_axis": "age_band",
                },
            }
        ],
    }

    stakeholders = {
        "study_id": args.study_id,
        "groups": [
            {
                "id": "primary",
                "label": "핵심 이용자",
                "mode": "synthetic",
                "data_source": "nemotron-personas-korea",
                "goals": "시간·비용 절감",
                "concerns": "오류 시 불이익",
            },
            {
                "id": "unverified_external",
                "label": "외부 플랫폼·감사·경영진 (합성 풀 부족)",
                "mode": "real_research_required",
                "reason": "Nemotron 일반 인구 풀로 대표 불가 — 실제 인터뷰·공개 자료로 검증",
                "goals": "리스크 통제",
                "concerns": "책임 소재",
            },
        ],
    }

    guide = {
        "study_id": args.study_id,
        "solution_alternatives": [
            "대안 A: 문제 상황 안내·체크리스트 우선",
            "대안 B: AI 초안 검토 + 본인 최종 확인",
            "대안 C: 사람 상담·기존 절차 간소화 병행",
        ],
        "sections": [
            {
                "stage": "1_recent_experience",
                "title": "최근 경험 장면 회상 (해법 언급 금지)",
                "questions": [
                    {
                        "id": "P1",
                        "hypothesis_id": "H1",
                        "text": "가장 최근에 이 일을 겪으셨을 때를 떠올려 주시겠어요? 처음 어떤 상황에서 시작했고, 어디서 가장 막히셨나요?",
                    }
                ],
            },
            {
                "stage": "2_pain_and_workaround",
                "title": "불편·오해·현재 우회 방식",
                "questions": [
                    {
                        "id": "P2",
                        "hypothesis_id": "H1",
                        "text": "그 과정에서 가장 헷갈리거나 불안했던 지점은 무엇이었고, 그때 누구에게 묻거나 어떻게 해결하셨나요?",
                    }
                ],
            },
            {
                "stage": "3_concept_and_alternatives",
                "title": "해법 대안 3종 비교 (마지막 단계)",
                "questions": [
                    {
                        "id": "P3",
                        "hypothesis_id": "H1",
                        "text": "세 가지 대안(체크리스트 안내 / AI 검토 후 본인 확인 / 사람 상담 병행) 중 실제로 쓰실 의향이 있는 것과 절대 쓰지 않을 조건을 말씀해 주세요.",
                    }
                ],
            },
        ],
    }

    fact_check = {
        "study_id": args.study_id,
        "checked_at": _now(),
        "items": [],
    }

    _write_json(os.path.join(study_dir, "decision.json"), decision)
    _write_json(os.path.join(study_dir, "hypotheses.json"), hypotheses)
    _write_json(os.path.join(study_dir, "stakeholders.json"), stakeholders)
    _write_json(os.path.join(study_dir, "guide.json"), guide)
    _write_json(os.path.join(study_dir, "fact_check.json"), fact_check)

    print(f"study initialized: {study_dir}")
    return 0


# ---------------------------------------------------------------------------
# 2. lint-guide (함정 #1: 유도 질문·해법 선제시·기각선 누락 린터)
# ---------------------------------------------------------------------------
def lint_guide_data(guide: Dict[str, Any], hypotheses: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    issues: List[Dict[str, str]] = []
    sections = guide.get("sections") or []
    all_questions: List[Tuple[int, str, str]] = []

    for s_idx, sec in enumerate(sections):
        for q in sec.get("questions") or []:
            qid = str(q.get("id") or f"S{s_idx}")
            text = str(q.get("text") or "").strip()
            all_questions.append((s_idx, qid, text))

    if not all_questions:
        issues.append({"severity": "ERROR", "code": "EMPTY_GUIDE", "detail": "질문이 0건입니다."})
    else:
        # 규칙 1: 첫 질문은 최근 경험 장면부터
        first_text = all_questions[0][2]
        if not EXPERIENCE_MARKERS.search(first_text):
            issues.append(
                {
                    "severity": "ERROR",
                    "code": "NO_RECENT_EXPERIENCE_OPENER",
                    "detail": f"첫 질문({all_questions[0][1]})이 구체적 최근 경험('마지막으로/최근/언제')으로 시작하지 않습니다.",
                }
            )

        # 규칙 2: 해법·콘셉트 제시는 후반부에 + 대안 2개 이상 병렬 제시
        alts = guide.get("solution_alternatives") or []
        if len(alts) < 2:
            issues.append(
                {
                    "severity": "ERROR",
                    "code": "INSUFFICIENT_ALTERNATIVES",
                    "detail": f"해법 대안이 {len(alts)}개뿐입니다. 단일 솔루션 편향을 막기 위해 최소 2-3개 대안을 함께 제시하세요.",
                }
            )
        if len(sections) >= 2:
            first_stage_texts = " ".join(t for s_idx, _, t in all_questions if s_idx == 0)
            if re.search(r"이 (앱|서비스|AI|기능|솔루션)을 쓰시겠|도입하면 어떨", first_stage_texts):
                issues.append(
                    {
                        "severity": "ERROR",
                        "code": "PREMATURE_SOLUTION_REVEAL",
                        "detail": "1단계(경험 탐색)에서부터 솔루션을 선제시했습니다. 해법은 마지막 단계로 미루세요.",
                    }
                )

        # 규칙 3: 유도 질문·편향 표현 스캔
        for _, qid, text in all_questions:
            for rx, msg in LEADING_PATTERNS:
                if rx.search(text):
                    issues.append(
                        {
                            "severity": "ERROR",
                            "code": "LEADING_QUESTION",
                            "detail": f"[{qid}] {msg} — 원문: {text[:80]}",
                        }
                    )

    # 규칙 4: 가설 사전 봉인 기각선 점검
    if hypotheses:
        hyps = hypotheses.get("hypotheses") if isinstance(hypotheses, dict) else hypotheses
        for h in hyps or []:
            if not str(h.get("falsify_if") or "").strip():
                issues.append(
                    {
                        "severity": "ERROR",
                        "code": "MISSING_FALSIFY_CRITERION",
                        "detail": f"가설 {h.get('id')}에 '이러면 가설을 버린다(falsify_if)' 기준이 누락되었습니다.",
                    }
                )

    errors = [x for x in issues if x["severity"] == "ERROR"]
    return {
        "passed": len(errors) == 0,
        "question_count": len(all_questions),
        "error_count": len(errors),
        "issues": issues,
    }


def cmd_lint_guide(args: argparse.Namespace) -> int:
    guide = json.load(open(args.guide, encoding="utf-8"))
    hyps = json.load(open(args.hypotheses, encoding="utf-8")) if args.hypotheses and os.path.exists(args.hypotheses) else None
    report = lint_guide_data(guide, hyps)
    if args.out:
        _write_json(args.out, report)
    print(f"guide lint: passed={report['passed']}, questions={report['question_count']}, errors={report['error_count']}")
    for iss in report["issues"]:
        print(f"  [{iss['severity']}] {iss['code']}: {iss['detail']}")
    return 0 if report["passed"] else 1


# ---------------------------------------------------------------------------
# 3. prepare-idi (엄격한 1인 1격리 패킷 생성)
# ---------------------------------------------------------------------------
def _select_personas(
    rows: List[Dict[str, Any]],
    indices: Optional[List[int]],
    max_n: int,
    by_segment: bool = True,
) -> List[Dict[str, Any]]:
    if indices:
        by_idx = {int(r["idx"]): r for r in rows}
        return [by_idx[i] for i in indices if i in by_idx]
    if not by_segment:
        return rows[:max_n]
    # 할당 세그먼트별 균등 라운드로빈 선택 (다양성 극대화)
    buckets: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for r in rows:
        buckets[str(r.get("quota_segment") or "default")].append(r)
    selected: List[Dict[str, Any]] = []
    keys = sorted(buckets.keys())
    pos = {k: 0 for k in keys}
    while len(selected) < max_n:
        progressed = False
        for k in keys:
            if pos[k] < len(buckets[k]) and len(selected) < max_n:
                selected.append(buckets[k][pos[k]])
                pos[k] += 1
                progressed = True
        if not progressed:
            break
    return selected


def _format_profile_md(p: Dict[str, Any]) -> str:
    fields_meta = [
        ("이름", p.get("persona_name")),
        ("UUID", p.get("uuid")),
        ("표본 idx", p.get("idx")),
        ("할당 세그먼트", p.get("quota_label") or p.get("quota_segment") or "-"),
        ("이해관계자", p.get("stakeholder_group") or "primary"),
        ("성별 / 연령", f"{p.get('sex', '-')} / {p.get('age', '-')}세"),
        ("거주지", f"{p.get('province', '-')} {p.get('district', '')}".strip()),
        ("직업", p.get("occupation", "-")),
        ("학력 / 전공", f"{p.get('education_level', '-')} / {p.get('bachelors_field', '-')}"),
        ("혼인 / 가족 / 주거", f"{p.get('marital_status', '-')} / {p.get('family_type', '-')} / {p.get('housing_type', '-')}"),
    ]
    lines = ["| 속성 | 값 |", "|---|---|"]
    for k, v in fields_meta:
        lines.append(f"| {k} | {v} |")

    narratives = [
        ("핵심 인물 서술 (persona)", "persona"),
        ("직업 맥락 (professional_persona)", "professional_persona"),
        ("가족·생활 (family_persona)", "family_persona"),
        ("문화적 배경 (cultural_background)", "cultural_background"),
        ("기술·역량 (skills_and_expertise)", "skills_and_expertise"),
        ("취미·관심사 (hobbies_and_interests)", "hobbies_and_interests"),
        ("스포츠·여가 (sports_persona)", "sports_persona"),
        ("예술·콘텐츠 (arts_persona)", "arts_persona"),
        ("여행 (travel_persona)", "travel_persona"),
        ("식생활 (culinary_persona)", "culinary_persona"),
        ("경력 목표 (career_goals_and_ambitions)", "career_goals_and_ambitions"),
    ]
    lines.append("")
    for title, key in narratives:
        val = p.get(key)
        if val:
            lines.append(f"### {title}")
            lines.append(str(val))
            lines.append("")
    return "\n".join(lines)


def cmd_prepare_idi(args: argparse.Namespace) -> int:
    rows = _load_jsonl(args.personas)
    if not rows:
        raise SystemExit(f"표본 파일이 비었거나 없습니다: {args.personas}")
    guide = json.load(open(args.guide, encoding="utf-8")) if args.guide and os.path.exists(args.guide) else {}
    idxs = [int(x) for x in args.idxs.split(",") if x.strip()] if args.idxs else None
    selected = _select_personas(rows, idxs, args.n, by_segment=True)

    os.makedirs(args.out, exist_ok=True)
    manifest = []

    for seq, p in enumerate(selected, 1):
        pid = f"IDI-{seq:02d}"
        packet = {
            "interview_id": pid,
            "epistemic_label": "합성 응답 · 검증 전 가설",
            "isolation_contract": {
                "single_persona_only": True,
                "cross_interviewee_visibility": False,
                "forbid_profile_fabrication": True,
                "allow_dont_know": True,
            },
            "persona_ref": {
                "idx": p["idx"],
                "uuid": p.get("uuid"),
                "persona_name": p.get("persona_name"),
                "quota_segment": p.get("quota_segment"),
                "stakeholder_group": p.get("stakeholder_group", "primary"),
            },
            "profile": p,
            "guide": guide,
            "transcript_output_schema": {
                "interview_id": pid,
                "persona_idx": p["idx"],
                "persona_uuid": p.get("uuid"),
                "persona_name": p.get("persona_name"),
                "quota_segment": p.get("quota_segment"),
                "stakeholder_group": p.get("stakeholder_group", "primary"),
                "one_liner": "핵심 한마디 (응답자 원문 인용)",
                "turns": [
                    {
                        "turn": 1,
                        "interviewer": "질문",
                        "respondent": "응답자 1인칭 발화",
                        "probe_reason": "왜 이 꼬리 질문을 던졌는가",
                        "codes": [{"type": "code|opportunity|caution|gap", "label": "짧은 코드", "quote": "발화 내 원문 인용"}],
                    }
                ],
                "stance_summary": {
                    "adoption": "yes|maybe|no",
                    "conditions": ["수용 조건"],
                    "dealbreakers": ["거부선"],
                    "ungrounded_assumptions": ["프로필에 없어 추정한 요소가 있으면 정직하게 기록"],
                },
            },
        }
        jpath = os.path.join(args.out, f"{pid}.json")
        mpath = os.path.join(args.out, f"{pid}.md")
        _write_json(jpath, packet)
        md = (
            f"# {pid} 격리 심층인터뷰 도시에 — {p.get('persona_name')} ({p.get('age')}세·{p.get('sex')}·{p.get('district')})\n\n"
            f"> **격리 계약**: 이 응답자 컨텍스트에는 다른 인터뷰 참여자 결과가 절대 주입되지 않는다. "
            f"프로필에 없는 사실은 임의로 단정하지 않고 '경험 없음/모르겠음'으로 답할 수 있다.\n\n"
            + _format_profile_md(p)
        )
        with open(mpath, "w", encoding="utf-8") as fh:
            fh.write(md)
        manifest.append(
            {
                "interview_id": pid,
                "persona_idx": p["idx"],
                "persona_uuid": p.get("uuid"),
                "persona_name": p.get("persona_name"),
                "quota_segment": p.get("quota_segment"),
                "packet_json": os.path.abspath(jpath),
                "packet_md": os.path.abspath(mpath),
            }
        )

    _write_json(os.path.join(args.out, "idi_manifest.json"), {"count": len(manifest), "packets": manifest})
    print(f"IDI packets prepared: {len(manifest)} isolated dossiers -> {args.out}")
    return 0


# ---------------------------------------------------------------------------
# 4. prepare-fgi (4-8인 표적 집단 면접 세션 패킷 생성)
# ---------------------------------------------------------------------------
def cmd_prepare_fgi(args: argparse.Namespace) -> int:
    rows = _load_jsonl(args.personas)
    if not rows:
        raise SystemExit(f"표본 파일이 비었거나 없습니다: {args.personas}")
    size = max(4, min(8, args.size))
    idxs = [int(x) for x in args.idxs.split(",") if x.strip()] if args.idxs else None
    panel = _select_personas(rows, idxs, size, by_segment=True)
    guide = json.load(open(args.guide, encoding="utf-8")) if args.guide and os.path.exists(args.guide) else {}

    os.makedirs(args.out, exist_ok=True)
    sid = args.session_id or "FGI-01"

    ages = [int(p["age"]) for p in panel if p.get("age") is not None]
    sexes = Counter(str(p.get("sex") or "unknown") for p in panel)
    provinces = Counter(str(p.get("province") or "unknown") for p in panel)

    session = {
        "session_id": sid,
        "topic": args.topic or guide.get("study_id", "FGI 세션"),
        "epistemic_label": "합성 응답 · 검증 전 가설",
        "panel_size": len(panel),
        "panel_diversity": {
            "age_range": [min(ages), max(ages)] if ages else [],
            "sex_distribution": dict(sexes),
            "province_count": len(provinces),
        },
        "protocol_rounds": [
            {"round": 0, "name": "Pre-FGI Blind Stance", "rule": "토론 시작 전 각 패널이 서로의 의견을 보지 않은 상태에서 초기 입장·우려를 독립 기록한다."},
            {"round": 1, "name": "최근 경험 공유", "rule": "해법 언급 없이 각자 가장 최근에 겪은 구체 장면을 1인칭으로 공유한다."},
            {"round": 2, "name": "쟁점 분기·반박", "rule": "모더레이터가 서로 다른 두 경험을 짚어 주며 찬반이 아닌 '왜 다르게 겪었는지' 차이를 끌어낸다. 소수 의견 보호 필수."},
            {"round": 3, "name": "대안 3종 비교·스트레스 테스트", "rule": "단일 솔루션이 아니라 대안 2-3개를 나란히 놓고 각자의 거부선(dealbreaker)과 조건을 논쟁한다."},
            {"round": 4, "name": "Post-FGI Debrief & Stance Shift", "rule": "토론 후 각 패널이 독립적으로 입장 변화(none/softened/hardened/reversed)와 변화 사유(타인 논거 수용 vs 단순 동조 구분)를 기록한다."},
        ],
        "participants": [
            {
                "seat": f"P{i}",
                "persona_idx": p["idx"],
                "persona_uuid": p.get("uuid"),
                "persona_name": p.get("persona_name"),
                "age": p.get("age"),
                "sex": p.get("sex"),
                "district": p.get("district"),
                "occupation": p.get("occupation"),
                "quota_segment": p.get("quota_segment"),
                "stakeholder_group": p.get("stakeholder_group", "primary"),
                "profile": p,
            }
            for i, p in enumerate(panel, 1)
        ],
        "guide": guide,
        "transcript_output_schema": {
            "session_id": sid,
            "pre_stances": [{"seat": "P1", "persona_idx": 0, "persona_uuid": "...", "initial_stance": "yes|maybe|no", "initial_concern": "..."}],
            "rounds": [
                {
                    "round": 1,
                    "moderator_prompt": "...",
                    "utterances": [{"seat": "P1", "persona_idx": 0, "persona_uuid": "...", "text": "...", "reacts_to": None}],
                    "moderator_memo": "분기점 및 소수의견 메모",
                }
            ],
            "post_stances": [
                {
                    "seat": "P1",
                    "persona_idx": 0,
                    "persona_uuid": "...",
                    "final_stance": "yes|maybe|no",
                    "shift": "none|softened|hardened|reversed",
                    "shift_driver": "genuine_new_info|group_conformity|none",
                    "shift_reason": "...",
                }
            ],
            "emergent_fault_lines": ["집단 토론에서만 드러난 핵심 갈등 축"],
            "consensus_conditions": ["다수가 동의한 최소 도입 조건"],
        },
    }

    jpath = os.path.join(args.out, f"{sid}.json")
    mpath = os.path.join(args.out, f"{sid}.md")
    _write_json(jpath, session)

    md_lines = [
        f"# {sid} 표적 집단 면접(FGI) 패널 구성 ({len(panel)}명)",
        "",
        "| 좌석 | 이름 | 연령·성별 | 지역 | 직업 | 세그먼트 | UUID |",
        "|---|---|---|---|---|---|---|",
    ]
    for pt in session["participants"]:
        md_lines.append(
            f"| {pt['seat']} | {pt['persona_name']} | {pt['age']}·{pt['sex']} | {pt['district']} | {pt['occupation']} | {pt['quota_segment'] or '-'} | `{str(pt['persona_uuid'])[:12]}` |"
        )
    md_lines += ["", "## 진행 라운드 계약"]
    for rd in session["protocol_rounds"]:
        md_lines.append(f"- **Round {rd['round']} ({rd['name']})**: {rd['rule']}")

    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md_lines) + "\n")

    print(f"FGI session prepared: {sid} ({len(panel)} panelists) -> {jpath}")
    return 0


# ---------------------------------------------------------------------------
# 5. audit (6-Gate 결정론 함정 감사기)
# ---------------------------------------------------------------------------
def _pairwise_jaccard(texts: List[str]) -> Tuple[float, List[Dict[str, Any]]]:
    if len(texts) < 2:
        return 0.0, []
    sets = [set(TOKEN_RE.findall(t.lower())) for t in texts]
    sims = []
    for a, b in combinations(sets, 2):
        u = a | b
        if u:
            sims.append(len(a & b) / len(u))
    ng_doc: Counter = Counter()
    for t in texts:
        ws = TOKEN_RE.findall(t.lower())
        for ng in {" ".join(ws[i : i + 3]) for i in range(max(0, len(ws) - 2))}:
            ng_doc[ng] += 1
    repeated = [
        {"phrase": ng, "count": c, "pct": round(c / len(texts) * 100, 1)}
        for ng, c in ng_doc.most_common(8)
        if c >= max(2, int(len(texts) * 0.4))
    ]
    return round(sum(sims) / max(len(sims), 1), 4), repeated


def run_audit(study_dir: str, personas_path: str) -> Dict[str, Any]:
    personas = _load_jsonl(personas_path)
    by_idx = {int(r["idx"]): r for r in personas}
    by_uuid = {str(r.get("uuid")): r for r in personas if r.get("uuid")}

    # Load artifacts
    agg_path = os.path.join(study_dir, "aggregate", "pass2_aggregate.json")
    if not os.path.exists(agg_path):
        agg_path = os.path.join(study_dir, "aggregate", "pass1_aggregate.json")
    survey_agg = json.load(open(agg_path, encoding="utf-8")) if os.path.exists(agg_path) else None

    idi_dir = os.path.join(study_dir, "idi", "transcripts")
    idi_docs = []
    if os.path.isdir(idi_dir):
        for fn in sorted(os.listdir(idi_dir)):
            if fn.endswith(".json"):
                idi_docs.append(json.load(open(os.path.join(idi_dir, fn), encoding="utf-8")))

    fgi_dir = os.path.join(study_dir, "fgi", "transcripts")
    fgi_docs = []
    if os.path.isdir(fgi_dir):
        for fn in sorted(os.listdir(fgi_dir)):
            if fn.endswith(".json"):
                fgi_docs.append(json.load(open(os.path.join(fgi_dir, fn), encoding="utf-8")))

    fact_path = os.path.join(study_dir, "fact_check.json")
    fact_doc = json.load(open(fact_path, encoding="utf-8")) if os.path.exists(fact_path) else {"items": []}

    decision_path = os.path.join(study_dir, "decision.json")
    decision_doc = json.load(open(decision_path, encoding="utf-8")) if os.path.exists(decision_path) else {}

    # Gate 1: UUID, Missing-Response & Duplicate Integrity (ID 날조·UUID 누락·응답 누락·중복 0건 강제)
    id_errors: List[str] = []
    checked_refs = 0
    survey_missing_count = 0
    survey_duplicate_count = 0
    if survey_agg and survey_agg.get("id_violation_count", 0) > 0:
        for v in survey_agg.get("id_violations") or ["survey id violation"]:
            if v not in id_errors:
                id_errors.append(v)

    def _check_ref(src: str, idx_val: Any, uuid_val: Any) -> None:
        nonlocal checked_refs
        checked_refs += 1
        try:
            i_int = int(idx_val) if idx_val is not None else None
        except (ValueError, TypeError):
            id_errors.append(f"{src}: 정수가 아닌 persona_idx={idx_val}")
            return
        if i_int is None or i_int not in by_idx:
            id_errors.append(f"{src}: 존재하지 않는 persona_idx={idx_val}")
            return
        real_uuid = str(by_idx[i_int].get("uuid") or "").strip()
        got_uuid = str(uuid_val or "").strip()
        if not got_uuid:
            id_errors.append(f"{src}: persona_uuid 누락 (idx={i_int})")
        elif real_uuid and got_uuid != real_uuid:
            id_errors.append(f"{src}: uuid 불일치 (got={got_uuid}, expected={real_uuid})")

    # 1a) Raw Survey Judgments Direct Verification (pass1 & pass2)
    judg_dir = os.path.join(study_dir, "judgments")
    if os.path.isdir(judg_dir):
        for pass_name in ("pass1", "pass2"):
            pfiles = sorted(glob.glob(os.path.join(judg_dir, f"{pass_name}_*.jsonl")))
            if not pfiles:
                continue
            seen_p_idxs: Dict[int, str] = {}
            seen_p_uuids: Dict[str, str] = {}
            for pf in pfiles:
                bfn = os.path.basename(pf)
                for ln, raw in enumerate(open(pf, encoding="utf-8"), 1):
                    line = raw.strip()
                    if not line:
                        continue
                    loc = f"SURVEY:{pass_name}:{bfn}:{ln}"
                    try:
                        jr = json.loads(line)
                    except json.JSONDecodeError as exc:
                        id_errors.append(f"{loc}: JSON 파싱 실패 ({exc})")
                        continue
                    raw_idx = jr.get("idx", jr.get("persona_idx"))
                    raw_uid = jr.get("uuid")
                    _check_ref(loc, raw_idx, raw_uid)
                    try:
                        i_int = int(raw_idx)
                        if i_int in seen_p_idxs:
                            survey_duplicate_count += 1
                            id_errors.append(f"{loc}: 중복 idx={i_int} (최초={seen_p_idxs[i_int]})")
                        else:
                            seen_p_idxs[i_int] = loc
                    except (ValueError, TypeError):
                        pass
                    uid_s = str(raw_uid or "").strip()
                    if uid_s:
                        if uid_s in seen_p_uuids:
                            survey_duplicate_count += 1
                            id_errors.append(f"{loc}: 중복 uuid={uid_s} (최초={seen_p_uuids[uid_s]})")
                        else:
                            seen_p_uuids[uid_s] = loc
            if by_idx:
                missing_for_pass = sorted(set(by_idx.keys()) - set(seen_p_idxs.keys()))
                if missing_for_pass:
                    survey_missing_count += len(missing_for_pass)
                    preview = ",".join(map(str, missing_for_pass[:10]))
                    id_errors.append(
                        f"SURVEY:{pass_name}: 표본 응답 누락 {len(missing_for_pass)}건 (idx={preview}{'...' if len(missing_for_pass) > 10 else ''})"
                    )

    # 1b) Stage 2 Monetization Ladder Direct Verification (when present)
    s2_spec_path = os.path.join(study_dir, "stage2_monetization", "ladder_spec.json")
    s2_judg_dir = os.path.join(study_dir, "stage2_monetization", "judgments")
    if os.path.exists(s2_spec_path) and os.path.isdir(s2_judg_dir):
        s2_spec = json.load(open(s2_spec_path, encoding="utf-8"))
        s2_targets = [int(x) for x in (s2_spec.get("target_idxs") or [])]
        lfiles = sorted(glob.glob(os.path.join(s2_judg_dir, "ladder_*.jsonl")))
        if lfiles:
            seen_l_idxs: Dict[int, str] = {}
            seen_l_uuids: Dict[str, str] = {}
            for lf in lfiles:
                bfn = os.path.basename(lf)
                for ln, raw in enumerate(open(lf, encoding="utf-8"), 1):
                    line = raw.strip()
                    if not line:
                        continue
                    loc = f"STAGE2:{bfn}:{ln}"
                    try:
                        lr = json.loads(line)
                    except json.JSONDecodeError as exc:
                        id_errors.append(f"{loc}: JSON 파싱 실패 ({exc})")
                        continue
                    raw_idx = lr.get("idx", lr.get("persona_idx"))
                    raw_uid = lr.get("uuid")
                    _check_ref(loc, raw_idx, raw_uid)
                    try:
                        i_int = int(raw_idx)
                        if i_int in seen_l_idxs:
                            survey_duplicate_count += 1
                            id_errors.append(f"{loc}: 중복 idx={i_int} (최초={seen_l_idxs[i_int]})")
                        else:
                            seen_l_idxs[i_int] = loc
                    except (ValueError, TypeError):
                        pass
                    uid_s = str(raw_uid or "").strip()
                    if uid_s:
                        if uid_s in seen_l_uuids:
                            survey_duplicate_count += 1
                            id_errors.append(f"{loc}: 중복 uuid={uid_s} (최초={seen_l_uuids[uid_s]})")
                        else:
                            seen_l_uuids[uid_s] = loc
            missing_s2 = sorted(set(s2_targets) - set(seen_l_idxs.keys()))
            if missing_s2:
                survey_missing_count += len(missing_s2)
                id_errors.append(f"STAGE2: 대상 페르소나 응답 누락 {len(missing_s2)}건 (idx={missing_s2[:10]})")

    # 1c) IDI, FGI (pre/rounds/post) & Distilled Cards Verification
    seen_idi_ids: set = set()
    for d in idi_docs:
        iid = str(d.get("interview_id") or "")
        if iid in seen_idi_ids:
            id_errors.append(f"IDI:{iid}: 중복 interview_id")
        seen_idi_ids.add(iid)
        _check_ref(f"IDI:{iid}", d.get("persona_idx"), d.get("persona_uuid"))
    for f in fgi_docs:
        sid = f.get("session_id")
        pre_seats = []
        for st in f.get("pre_stances") or []:
            pre_seats.append(str(st.get("seat") or ""))
            _check_ref(f"FGI:{sid}:pre:{st.get('seat')}", st.get("persona_idx"), st.get("persona_uuid"))
        if len(pre_seats) != len(set(pre_seats)):
            id_errors.append(f"FGI:{sid}: pre_stances 좌석 중복")
        for rd in f.get("rounds") or []:
            for ut in rd.get("utterances") or []:
                _check_ref(f"FGI:{sid}:r{rd.get('round')}:{ut.get('seat')}", ut.get("persona_idx"), ut.get("persona_uuid"))
        post_seats = []
        for pst in f.get("post_stances") or []:
            post_seats.append(str(pst.get("seat") or ""))
            _check_ref(f"FGI:{sid}:post:{pst.get('seat')}", pst.get("persona_idx"), pst.get("persona_uuid"))
        if len(post_seats) != len(set(post_seats)):
            id_errors.append(f"FGI:{sid}: post_stances 좌석 중복")
        if pre_seats and set(pre_seats) != set(post_seats):
            id_errors.append(f"FGI:{sid}: pre_stances와 post_stances 좌석 불일치 ({sorted(set(pre_seats) ^ set(post_seats))})")

    cards_path = os.path.join(study_dir, "cards.json")
    if os.path.exists(cards_path):
        cdoc = json.load(open(cards_path, encoding="utf-8"))
        clist = cdoc.get("cards") if isinstance(cdoc, dict) else cdoc
        for c in clist or []:
            cid = c.get("card_id") or c.get("segment")
            for ei, ev in enumerate(c.get("evidence") or []):
                if ev.get("persona_idx") is not None or ev.get("persona_uuid") is not None:
                    _check_ref(f"CARD:{cid}:ev{ei}", ev.get("persona_idx"), ev.get("persona_uuid"))

    g1_pass = len(id_errors) == 0 and (checked_refs > 0 or survey_agg is not None)

    # Gate 2: Quote & Profile Grounding (빈칸 채우기 & 인용 실물 확인)
    grounding_issues: List[str] = []
    ungrounded_notes: List[str] = []
    quote_checks = 0
    for d in idi_docs:
        turn_blob = " ".join(str(t.get("respondent") or "") for t in d.get("turns") or [])
        for t in d.get("turns") or []:
            for c in t.get("codes") or []:
                q = str(c.get("quote") or "").strip()
                if q:
                    quote_checks += 1
                    if q not in turn_blob:
                        grounding_issues.append(f"IDI:{d.get('interview_id')} 코드 인용문이 발화 원문에 없음: {q[:50]}")
        for ua in (d.get("stance_summary") or {}).get("ungrounded_assumptions") or []:
            ungrounded_notes.append(f"{d.get('interview_id')}: {ua}")
    g2_pass = len(grounding_issues) == 0

    # Gate 3: Subgroup Distribution & Simpson's Paradox Visibility
    div_alerts = (survey_agg or {}).get("divergence_alerts") or []
    subgroups_present = bool((survey_agg or {}).get("subgroups"))
    g3_pass = True if (survey_agg is None or subgroups_present) else False

    # Gate 4: Model Convergence Audit (IDI/FGI/Survey)
    idi_texts = [
        " ".join(str(t.get("respondent") or "") for t in d.get("turns") or [])
        for d in idi_docs
    ]
    idi_jaccard, idi_repeated = _pairwise_jaccard(idi_texts)
    fgi_by_seat: Dict[str, List[str]] = defaultdict(list)
    for f in fgi_docs:
        for rd in f.get("rounds") or []:
            for ut in rd.get("utterances") or []:
                fgi_by_seat[f"{f.get('session_id')}:{ut.get('seat')}"].append(str(ut.get("text") or ""))
    fgi_texts = [" ".join(v) for v in fgi_by_seat.values()]
    fgi_jaccard, fgi_repeated = _pairwise_jaccard(fgi_texts)
    survey_conv_warn = bool(((survey_agg or {}).get("convergence") or {}).get("warning"))
    conv_warning = survey_conv_warn or idi_jaccard >= 0.35 or fgi_jaccard >= 0.35

    # Gate 5: Survey vs Qualitative Discrepancy Detector (설문 vs 인터뷰 괴리 포착)
    discrepancies: List[Dict[str, Any]] = []
    if survey_agg and idi_docs:
        seg_sub = (survey_agg.get("subgroups") or {}).get("quota_segment") or {}
        idi_by_seg: Dict[str, List[str]] = defaultdict(list)
        for d in idi_docs:
            seg = str(d.get("quota_segment") or by_idx.get(int(d.get("persona_idx", -1)), {}).get("quota_segment") or "")
            ad = str((d.get("stance_summary") or {}).get("adoption") or "")
            if seg and ad:
                idi_by_seg[seg].append(ad)
        for seg, ads in idi_by_seg.items():
            if seg in seg_sub and len(ads) >= 1:
                survey_pos = seg_sub[seg].get("yes_maybe_rate", 0.0)
                idi_pos = sum(1 for a in ads if a in ("yes", "maybe")) / len(ads)
                gap = round(abs(survey_pos - idi_pos) * 100, 1)
                if gap >= 30.0:
                    discrepancies.append(
                        {
                            "segment": seg,
                            "survey_yes_maybe_pct": round(survey_pos * 100, 1),
                            "idi_yes_maybe_pct": round(idi_pos * 100, 1),
                            "gap_pct_pt": gap,
                            "note": f"세그먼트 '{seg}'에서 설문({survey_pos*100:.0f}%)과 심층인터뷰({idi_pos*100:.0f}%) 간 {gap}%p 괴리 발견 — 숨은 우려/사회적 바람직성 편향 점검 필요",
                        }
                    )

    # FGI conformity check
    fgi_conformity_alerts: List[str] = []
    for f in fgi_docs:
        posts = f.get("post_stances") or []
        if posts:
            conf = sum(1 for p in posts if p.get("shift_driver") == "group_conformity")
            changed = sum(1 for p in posts if p.get("shift") not in (None, "none"))
            if changed == len(posts) and len(posts) >= 4:
                fgi_conformity_alerts.append(f"{f.get('session_id')}: 전원(100%) 입장 변화 — 과잉 동조 의심")
            elif conf > len(posts) / 2:
                fgi_conformity_alerts.append(f"{f.get('session_id')}: 단순 집단 동조({conf}/{len(posts)}) 과다")

    # Gate 6: Fact-Check, Epistemic Hygiene & Synthetic-vs-Real Conversion Separation
    fc_items = fact_doc.get("items") or []
    fc_errors = [
        f"잘못된 팩트체크 상태: {it.get('status')}"
        for it in fc_items
        if it.get("status") not in VALID_FACT_STATUSES
    ]
    has_real_next = len(decision_doc.get("next_real_validations") or []) > 0
    has_epistemic = "가설" in str(decision_doc.get("epistemic_label") or "")

    conv_ledger = (
        decision_doc.get("conversion_separation_ledger")
        or (survey_agg or {}).get("intent_vs_real_conversion")
        or {}
    )
    obs_real = conv_ledger.get("observed_real_conversion") or {}
    if (
        obs_real.get("actual_purchase_rate") is not None
        or obs_real.get("actual_purchase_rate_pct") is not None
    ) and not obs_real.get("sample_n"):
        fc_errors.append("실제 구매율(actual_purchase_rate)이 기록되었으나 실측 표본 수(sample_n) 근거가 누락됨 (합성 의향 혼입 금지)")

    s2_agg_path = os.path.join(study_dir, "stage2_monetization", "aggregate", "ladder_aggregate.json")
    s2_sig_disclaimed = True
    if os.path.exists(s2_agg_path):
        s2_agg = json.load(open(s2_agg_path, encoding="utf-8"))
        mcn = s2_agg.get("vs_stage1_cash_mcnemar") or {}
        if mcn.get("is_real_market_significance") is True:
            fc_errors.append("Stage 2 합성 McNemar 검정을 실제 시장 통계 유의성(is_real_market_significance=True)으로 오기함")
            s2_sig_disclaimed = False

    g6_pass = len(fc_errors) == 0 and has_epistemic

    gates = {
        "G1_uuid_integrity": {
            "pass": g1_pass,
            "checked_refs": checked_refs,
            "survey_missing_count": survey_missing_count,
            "survey_duplicate_count": survey_duplicate_count,
            "error_count": len(id_errors),
            "errors": id_errors,
        },
        "G2_quote_grounding": {
            "pass": g2_pass,
            "quote_checks": quote_checks,
            "error_count": len(grounding_issues),
            "errors": grounding_issues,
            "ungrounded_assumptions_logged": ungrounded_notes,
        },
        "G3_subgroup_distribution": {
            "pass": g3_pass,
            "divergence_alert_count": len(div_alerts),
            "alerts": div_alerts,
        },
        "G4_model_convergence": {
            "pass": not conv_warning,
            "warning": conv_warning,
            "idi_mean_jaccard": idi_jaccard,
            "idi_repeated_3grams": idi_repeated,
            "fgi_mean_jaccard": fgi_jaccard,
            "fgi_repeated_3grams": fgi_repeated,
            "survey_convergence": (survey_agg or {}).get("convergence"),
        },
        "G5_survey_qual_discrepancy": {
            "pass": True,  # 괴리는 오류가 아니라 중요한 발견 신호!
            "discrepancy_count": len(discrepancies),
            "discrepancies": discrepancies,
            "fgi_conformity_alerts": fgi_conformity_alerts,
        },
        "G6_epistemic_and_factcheck": {
            "pass": g6_pass,
            "fact_check_count": len(fc_items),
            "fact_check_status_counts": dict(Counter(it.get("status") for it in fc_items)),
            "has_next_real_validations": has_real_next,
            "synthetic_vs_real_conversion_separated": bool(conv_ledger),
            "stage2_synthetic_significance_disclaimed": s2_sig_disclaimed,
            "errors": fc_errors,
        },
    }

    hard_fail = not (g1_pass and g2_pass and g3_pass and g6_pass)
    return {
        "audited_at": _now(),
        "epistemic_banner": "합성 응답 · 검증 전 가설 (Agreement is not fidelity)",
        "overall_gate": "FAIL" if hard_fail else ("PASS_WITH_WARNINGS" if (conv_warning or fgi_conformity_alerts or not has_real_next) else "PASS"),
        "counts": {
            "sampled_personas": len(personas),
            "survey_n": (survey_agg or {}).get("n", 0),
            "idi_count": len(idi_docs),
            "fgi_count": len(fgi_docs),
        },
        "gates": gates,
    }


def cmd_audit(args: argparse.Namespace) -> int:
    report = run_audit(os.path.abspath(args.study_dir), os.path.abspath(args.personas))
    out_dir = os.path.join(os.path.abspath(args.study_dir), "audit")
    os.makedirs(out_dir, exist_ok=True)
    jpath = os.path.join(out_dir, "audit_report.json")
    _write_json(jpath, report)

    g = report["gates"]
    md = [
        f"# 합성 리서치 6-게이트 감사 리포트 ({report['overall_gate']})",
        "",
        f"> **{report['epistemic_banner']}**",
        "",
        f"- 표본: {report['counts']['sampled_personas']}명 / 설문: {report['counts']['survey_n']}명 / IDI: {report['counts']['idi_count']}건 / FGI: {report['counts']['fgi_count']}세션",
        "",
        "| 게이트 | 판정 | 요약 |",
        "|---|---|---|",
        f"| G1 UUID·누락·중복 정합성 | {'PASS' if g['G1_uuid_integrity']['pass'] else 'FAIL'} | 검증 참조 {g['G1_uuid_integrity']['checked_refs']}건, 누락 {g['G1_uuid_integrity']['survey_missing_count']}건, 중복 {g['G1_uuid_integrity']['survey_duplicate_count']}건, 오류 {g['G1_uuid_integrity']['error_count']}건 |",
        f"| G2 인용·프로필 근거 | {'PASS' if g['G2_quote_grounding']['pass'] else 'FAIL'} | 인용 검증 {g['G2_quote_grounding']['quote_checks']}건, 오류 {g['G2_quote_grounding']['error_count']}건 |",
        f"| G3 서브그룹 분포 가시화 | {'PASS' if g['G3_subgroup_distribution']['pass'] else 'FAIL'} | 분포 분기 경보 {g['G3_subgroup_distribution']['divergence_alert_count']}건 |",
        f"| G4 모델 수렴도 검사 | {'WARN' if g['G4_model_convergence']['warning'] else 'PASS'} | IDI Jaccard={g['G4_model_convergence']['idi_mean_jaccard']}, FGI Jaccard={g['G4_model_convergence']['fgi_mean_jaccard']} |",
        f"| G5 설문-정성 괴리 탐지 | INFO | 세그먼트 괴리 {g['G5_survey_qual_discrepancy']['discrepancy_count']}건, FGI 동조 경보 {len(g['G5_survey_qual_discrepancy']['fgi_conformity_alerts'])}건 |",
        f"| G6 팩트체크·인식론 위생 | {'PASS' if g['G6_epistemic_and_factcheck']['pass'] else 'FAIL'} | 팩트체크 {g['G6_epistemic_and_factcheck']['fact_check_count']}건, 실제검증계획={'있음' if g['G6_epistemic_and_factcheck']['has_next_real_validations'] else '누락'} |",
    ]
    mpath = os.path.join(out_dir, "audit_report.md")
    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    print(f"audit complete: {report['overall_gate']} -> {jpath}")
    return 0 if report["overall_gate"] != "FAIL" else 1


# ---------------------------------------------------------------------------
# 6. render-board (오프라인 인터랙티브 리서치 커맨드 보드 HTML 생성)
# ---------------------------------------------------------------------------
def cmd_render_board(args: argparse.Namespace) -> int:
    study_dir = os.path.abspath(args.study_dir)
    personas = _load_jsonl(args.personas)
    by_idx = {int(r["idx"]): r for r in personas}

    def _read_opt(rel: str, default: Any) -> Any:
        p = os.path.join(study_dir, rel)
        return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

    decision = _read_opt("decision.json", {})
    hypotheses = _read_opt("hypotheses.json", {"hypotheses": []})
    stakeholders = _read_opt("stakeholders.json", {"groups": []})
    fact_check = _read_opt("fact_check.json", {"items": []})
    agg = _read_opt("aggregate/pass2_aggregate.json", None) or _read_opt("aggregate/pass1_aggregate.json", {})
    stage2_ladder = _read_opt("stage2_monetization/aggregate/ladder_aggregate.json", None)
    audit = _read_opt("audit/audit_report.json", None) or run_audit(study_dir, args.personas)

    idi_docs = []
    idi_dir = os.path.join(study_dir, "idi", "transcripts")
    if os.path.isdir(idi_dir):
        for fn in sorted(os.listdir(idi_dir)):
            if fn.endswith(".json"):
                d = json.load(open(os.path.join(idi_dir, fn), encoding="utf-8"))
                d["_profile"] = by_idx.get(int(d.get("persona_idx", -1)), {})
                idi_docs.append(d)

    fgi_docs = []
    fgi_dir = os.path.join(study_dir, "fgi", "transcripts")
    if os.path.isdir(fgi_dir):
        for fn in sorted(os.listdir(fgi_dir)):
            if fn.endswith(".json"):
                fgi_docs.append(json.load(open(os.path.join(fgi_dir, fn), encoding="utf-8")))

    payload = {
        "decision": decision,
        "hypotheses": hypotheses,
        "stakeholders": stakeholders,
        "fact_check": fact_check,
        "aggregate": agg,
        "stage2_ladder": stage2_ladder,
        "audit": audit,
        "idi": idi_docs,
        "fgi": fgi_docs,
    }
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</script>", "<\\/script>")
    title = html.escape(str(decision.get("study_id") or "Synthetic User Research Command Board"))

    html_doc = f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>{title} — Synthetic User Research Board</title>
<style>
:root {{
  --bg:#0d1117; --panel:#161b22; --panel2:#1f2630; --border:#2d3643;
  --text:#e6edf3; --muted:#8b949e; --accent:#58a6ff; --green:#3fb950;
  --amber:#d29922; --red:#f85149; --purple:#bc8cff;
}}
* {{ box-sizing:border-box; }}
body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Pretendard","Noto Sans KR",sans-serif; background:var(--bg); color:var(--text); line-height:1.55; }}
.banner {{ background:linear-gradient(90deg,#3b2300,#4c1d00); border-bottom:1px solid var(--amber); padding:10px 24px; font-size:13px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; }}
.banner strong {{ color:#ffd479; }}
header {{ padding:24px; border-bottom:1px solid var(--border); background:var(--panel); }}
header h1 {{ margin:0 0 6px 0; font-size:24px; }}
header .sub {{ color:var(--muted); font-size:14px; }}
nav.tabs {{ display:flex; gap:8px; padding:12px 24px; background:var(--panel); border-bottom:1px solid var(--border); flex-wrap:wrap; position:sticky; top:0; z-index:10; }}
nav.tabs button {{ background:var(--panel2); color:var(--text); border:1px solid var(--border); padding:8px 14px; border-radius:8px; cursor:pointer; font-size:13px; font-weight:600; }}
nav.tabs button.active {{ background:var(--accent); color:#0b1016; border-color:var(--accent); }}
main {{ max-width:1280px; margin:0 auto; padding:24px; }}
section.view {{ display:none; }}
section.view.active {{ display:block; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(280px,1fr)); gap:16px; margin-bottom:20px; }}
.card {{ background:var(--panel); border:1px solid var(--border); border-radius:12px; padding:18px; }}
.card h3 {{ margin:0 0 10px 0; font-size:16px; }}
.kpi {{ font-size:28px; font-weight:800; }}
.badge {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:700; }}
.b-pass,.b-sup {{ background:rgba(63,185,80,.18); color:var(--green); border:1px solid rgba(63,185,80,.4); }}
.b-warn,.b-cond {{ background:rgba(210,153,34,.18); color:var(--amber); border:1px solid rgba(210,153,34,.4); }}
.b-fail,.b-cnt {{ background:rgba(248,81,73,.18); color:var(--red); border:1px solid rgba(248,81,73,.4); }}
.b-info {{ background:rgba(88,166,255,.18); color:var(--accent); border:1px solid rgba(88,166,255,.4); }}
.b-code {{ background:rgba(188,140,255,.18); color:var(--purple); border:1px solid rgba(188,140,255,.4); }}
.delta-box {{ display:grid; grid-template-columns:1fr auto 1fr; gap:14px; align-items:center; }}
.bar-row {{ margin:8px 0; }}
.bar-label {{ display:flex; justify-content:space-between; font-size:13px; margin-bottom:4px; }}
.bar-track {{ height:10px; background:var(--panel2); border-radius:6px; overflow:hidden; }}
.bar-fill {{ height:100%; background:var(--accent); border-radius:6px; }}
.split-pane {{ display:grid; grid-template-columns:320px 1fr; gap:16px; }}
@media (max-width:860px) {{ .split-pane {{ grid-template-columns:1fr; }} .delta-box {{ grid-template-columns:1fr; }} }}
.idi-item {{ padding:12px; border:1px solid var(--border); border-radius:10px; margin-bottom:10px; cursor:pointer; background:var(--panel2); }}
.idi-item.active {{ border-color:var(--accent); background:#182436; }}
.turn {{ border-left:3px solid var(--border); padding-left:14px; margin:14px 0; }}
.turn .q {{ color:var(--accent); font-weight:600; margin-bottom:4px; }}
.turn .a {{ margin-bottom:6px; }}
.codes {{ display:flex; flex-wrap:wrap; gap:6px; margin-top:6px; }}
table {{ width:100%; border-collapse:collapse; font-size:13px; }}
th,td {{ padding:8px 10px; border-bottom:1px solid var(--border); text-align:left; vertical-align:top; }}
th {{ color:var(--muted); font-weight:600; }}
.alert-box {{ padding:12px 14px; border-radius:10px; border:1px solid var(--amber); background:rgba(210,153,34,.1); margin-bottom:10px; font-size:13px; }}
.muted {{ color:var(--muted); font-size:13px; }}
</style>
</head>
<body>
<div class="banner">
  <div><strong>합성 응답 · 검증 전 가설</strong> — Agreement is not fidelity. 이 보드의 신호는 확정이 아니라 실제 사용자 검증으로 확인할 가설입니다.</div>
  <div id="gate-pill"></div>
</div>
<header>
  <h1 id="study-title"></h1>
  <div class="sub" id="study-sub"></div>
</header>
<nav class="tabs">
  <button class="active" data-tab="overview">① 결정 & 가설</button>
  <button data-tab="survey">② 서브그룹 분포 (Survey)</button>
  <button data-tab="idi">③ 심층인터뷰 (IDI)</button>
  <button data-tab="fgi">④ 표적집단면접 (FGI)</button>
  <button data-tab="audit">⑤ 6-게이트 감사 & 팩트체크</button>
</nav>
<main>
  <section id="view-overview" class="view active"></section>
  <section id="view-survey" class="view"></section>
  <section id="view-idi" class="view"></section>
  <section id="view-fgi" class="view"></section>
  <section id="view-audit" class="view"></section>
</main>
<script id="research-data" type="application/json">{safe_json}</script>
<script>
const D = JSON.parse(document.getElementById('research-data').textContent);
const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[m]));

document.getElementById('study-title').textContent = D.decision.decision_question || D.decision.study_id || 'Synthetic Research Board';
document.getElementById('study-sub').textContent = `결정권자: ${{D.decision.decision_owner || '-'}} · 표본 ${{D.audit.counts.sampled_personas}}명 · 설문 ${{D.audit.counts.survey_n}}명 · IDI ${{D.audit.counts.idi_count}}건 · FGI ${{D.audit.counts.fgi_count}}세션`;
const gp = D.audit.overall_gate || 'PASS';
document.getElementById('gate-pill').innerHTML = `<span class="badge ${{gp==='PASS'?'b-pass':gp==='FAIL'?'b-fail':'b-warn'}}">AUDIT GATE: ${{esc(gp)}}</span>`;

document.querySelectorAll('nav.tabs button').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('nav.tabs button').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('section.view').forEach(v => v.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('view-' + btn.dataset.tab).classList.add('active');
  }});
}});

// ① Overview
(() => {{
  const el = document.getElementById('view-overview');
  const sigMap = Object.fromEntries((D.aggregate.hypothesis_signals || []).map(x => [x.id, x]));
  const hyps = (D.hypotheses.hypotheses || []).map(h => {{
    const s = sigMap[h.id] || {{}};
    const sig = s.signal || 'QUALITATIVE';
    const cls = sig==='COUNTER_SIGNAL'?'b-cnt':sig==='CONDITIONAL_SIGNAL'?'b-cond':sig==='SUPPORT_SIGNAL'?'b-sup':'b-info';
    return `<tr><td><strong>${{esc(h.id)}}</strong></td><td>${{esc(h.statement)}}</td><td>${{esc(h.falsify_if)}}</td><td><span class="badge ${{cls}}">${{esc(sig)}}</span>${{s.observed_value!==undefined?` <span class="muted">(${{esc(s.observed_value)}}, n=${{esc(s.n)}})</span>`:''}}</td></tr>`;
  }}).join('');
  const stks = (D.stakeholders.groups || []).map(g => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
        <strong>${{esc(g.label)}}</strong>
        <span class="badge ${{g.mode==='synthetic'?'b-pass':'b-warn'}}">${{g.mode==='synthetic'?'합성 조사':'실제 조사 필요'}}</span>
      </div>
      <div class="muted">얻고 싶은 것: ${{esc(g.goals || '-')}}</div>
      <div class="muted">우려: ${{esc(g.concerns || '-')}}</div>
      ${{g.reason?`<div class="muted" style="margin-top:6px;">사유: ${{esc(g.reason)}}</div>`:''}}
    </div>`).join('');
  const nexts = (D.decision.next_real_validations || []).map((n,i) => `<li><strong>0${{i+1}}</strong> ${{esc(typeof n==='string'?n:`${{n.question}} — ${{n.method}} (${{n.hypothesis||''}})`)}}</li>`).join('') || '<li class="muted">아직 실제 검증 항목이 등록되지 않았습니다.</li>';

  const nTot = Math.max(D.aggregate?.n || 1, 1);
  const ad = D.aggregate?.adoption || {{}};
  const pay = D.aggregate?.payment || {{}};
  const synYesPct = (((ad.yes || 0) / nTot) * 100).toFixed(1);
  const synPaidPct = ((((pay.lifetime || 0) + (pay.monthly || 0) + (pay.paid || 0)) / nTot) * 100).toFixed(1);
  const realObs = (D.decision?.conversion_separation_ledger?.observed_real_conversion) || (D.aggregate?.intent_vs_real_conversion?.observed_real_conversion) || {{}};
  const realAdoptTxt = realObs.actual_signup_rate_pct != null ? `${{esc(realObs.actual_signup_rate_pct)}}% (n=${{esc(realObs.sample_n)}})` : (realObs.actual_adoption_rate != null ? `${{esc((realObs.actual_adoption_rate*100).toFixed(1))}}% (n=${{esc(realObs.sample_n)}})` : '미측정 (UNMEASURED)');
  const realBuyTxt = realObs.actual_purchase_rate_pct != null ? `${{esc(realObs.actual_purchase_rate_pct)}}% (n=${{esc(realObs.sample_n)}})` : (realObs.actual_purchase_rate != null ? `${{esc((realObs.actual_purchase_rate*100).toFixed(1))}}% (n=${{esc(realObs.sample_n)}})` : '미측정 (UNMEASURED)');
  const s2Warn = D.stage2_ladder?.vs_stage1_cash_mcnemar ? `<div class="alert-box" style="margin-top:12px;">⚠️ <strong>가격 실험 해석 주의:</strong> Stage 2 Exact McNemar <code>p=${{esc(D.stage2_ladder.vs_stage1_cash_mcnemar.exact_two_sided_p)}}</code>는 동일 LLM 합성 응답 간 프롬프트 조건 민감도일 뿐 <strong>실제 시장의 통계적 유의성이 아닙니다.</strong> 실제 페이월·결제 전환율은 반드시 분리 측정하세요.</div>` : '';

  el.innerHTML = `
    <div class="card" style="margin-bottom:18px;">
      <h3>결정안 변화 (Decision Delta · 검증 전 후보)</h3>
      <div class="delta-box">
        <div class="card" style="background:var(--panel2);"><div class="muted">조사 전 결정안</div><div style="font-weight:700;margin-top:4px;">${{esc(D.decision.before_decision || D.decision.decision_question || D.decision.decision_before || D.decision.decision)}}</div></div>
        <div style="font-size:24px;text-align:center;color:var(--accent);">→</div>
        <div class="card" style="background:var(--panel2);border-color:var(--accent);"><div class="muted">조사 후 결정안 후보 (실제 검증 전)</div><div style="font-weight:700;margin-top:4px;">${{esc(D.decision.after_decision_candidate || D.decision.decision_after_candidate || '조사 신호 종합 중')}}</div></div>
      </div>
    </div>
    <div class="card" style="margin-bottom:18px;">
      <h3>합성 진술 의향 vs 실제 시장 구매율 분리 원장 (Synthetic Intent != Real Conversion)</h3>
      <table>
        <thead><tr><th>지표 구분</th><th>합성 페르소나 진술 신호 (Synthetic Stated Intent)</th><th>실제 시장 실측치 (Observed Real Conversion)</th><th>해석 규율</th></tr></thead>
        <tbody>
          <tr><td><strong>채택·가입</strong></td><td><code>yes ${{synYesPct}}%</code> (n=${{esc(D.aggregate?.n || 0)}})</td><td><span class="badge b-warn">${{realAdoptTxt}}</span></td><td class="muted">합성 채택 의향은 문제 공감도 필터일 뿐 실제 가입률과 동일시 금지</td></tr>
          <tr><td><strong>유료 구매·결제</strong></td><td><code>paid/sub/lifetime ${{synPaidPct}}%</code> (n=${{esc(D.aggregate?.n || 0)}})</td><td><span class="badge b-warn">${{realBuyTxt}}</span></td><td class="muted">합성 지불 의향(WTP)과 실제 결제 전환율은 반드시 별도 슬롯에 분리 기록</td></tr>
        </tbody>
      </table>
      ${{s2Warn}}
    </div>
    <div class="card" style="margin-bottom:18px;">
      <h3>사전 봉인 가설 스코어카드</h3>
      <table><thead><tr><th>ID</th><th>가설</th><th>기각 기준</th><th>합성 신호</th></tr></thead><tbody>${{hyps}}</tbody></table>
    </div>
    <h3 style="margin:12px 0;">이해관계자 맵 (합성 가능 vs 실제 조사 이관)</h3>
    <div class="grid">${{stks}}</div>
    <div class="card"><h3>결정 전에 실제 사용자로 확인할 체크리스트</h3><ul style="padding-left:18px;margin:0;">${{nexts}}</ul></div>
  `;
}})();

// ② Survey Subgroups
(() => {{
  const el = document.getElementById('view-survey');
  const agg = D.aggregate || {{}};
  const alerts = (agg.divergence_alerts || []).map(a => `<div class="alert-box">⚠️ ${{esc(a.message)}}</div>`).join('');
  const axes = Object.keys(agg.subgroups || {{}});
  if (!axes.length) {{
    el.innerHTML = `<div class="card">서브그룹 집계 데이터가 없습니다.</div>`;
    return;
  }}
  el.innerHTML = `
    ${{alerts}}
    <div class="card" style="margin-bottom:16px;">
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
        <h3 style="margin:0;">서브그룹 분포 교차표 (평균 착시 방어)</h3>
        <div id="axis-btns" style="display:flex;gap:6px;flex-wrap:wrap;"></div>
      </div>
      <div id="axis-content" style="margin-top:14px;"></div>
    </div>
    <div class="card">
      <h3>주요 반대 논거 Top</h3>
      <ul>${{(agg.objections_top || []).map(([o,c]) => `<li>(${{c}}명) ${{esc(o)}}</li>`).join('') || '<li class="muted">없음</li>'}}</ul>
    </div>
  `;
  const renderAxis = ax => {{
    const grp = agg.subgroups[ax] || {{}};
    document.getElementById('axis-content').innerHTML = Object.entries(grp).map(([k,v]) => {{
      const pct = Math.round((v.yes_maybe_rate || 0)*100);
      const scoreTxt = v.score_mean !== undefined ? ` · 점수 평균 ${{v.score_mean}}` : '';
      return `<div class="bar-row">
        <div class="bar-label"><strong>${{esc(k)}} (n=${{v.n}})</strong><span>긍정/조건부 ${{pct}}%${{scoreTxt}} · adoption=${{esc(JSON.stringify(v.adoption))}}</span></div>
        <div class="bar-track"><div class="bar-fill" style="width:${{pct}}%;"></div></div>
      </div>`;
    }}).join('');
  }};
  const ab = document.getElementById('axis-btns');
  axes.forEach((ax, i) => {{
    const b = document.createElement('button');
    b.textContent = ax;
    b.style.cssText = 'background:var(--panel2);color:var(--text);border:1px solid var(--border);padding:6px 10px;border-radius:6px;cursor:pointer;font-size:12px;';
    b.onclick = () => renderAxis(ax);
    ab.appendChild(b);
    if (i === 0) renderAxis(ax);
  }});
}})();

// ③ IDI Explorer
(() => {{
  const el = document.getElementById('view-idi');
  if (!D.idi.length) {{ el.innerHTML = '<div class="card">기록된 IDI 녹취가 없습니다.</div>'; return; }}
  el.innerHTML = `<div class="split-pane"><div id="idi-list"></div><div id="idi-detail" class="card"></div></div>`;
  const list = document.getElementById('idi-list');
  const detail = document.getElementById('idi-detail');
  const show = idx => {{
    const d = D.idi[idx];
    const p = d._profile || {{}};
    list.querySelectorAll('.idi-item').forEach((n,i) => n.classList.toggle('active', i===idx));
    const turns = (d.turns || []).map(t => `
      <div class="turn">
        <div class="q">Q${{t.turn}}. ${{esc(t.interviewer)}}</div>
        <div class="a">${{esc(t.respondent)}}</div>
        ${{t.probe_reason?`<div class="muted">꼬리질문 의도: ${{esc(t.probe_reason)}}</div>`:''}}
        <div class="codes">${{(t.codes||[]).map(c => `<span class="badge ${{c.type==='opportunity'?'b-pass':c.type==='caution'?'b-fail':'b-code'}}">[${{esc(c.type)}}] ${{esc(c.label)}}</span>`).join('')}}</div>
      </div>`).join('');
    detail.innerHTML = `
      <div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;">
        <div><h3 style="margin:0;">${{esc(d.interview_id)}} · ${{esc(d.persona_name)}} (${{esc(p.age)}}세·${{esc(p.sex)}}·${{esc(p.district)}})</h3>
        <div class="muted">${{esc(p.occupation)}} · UUID: <code>${{esc(d.persona_uuid)}}</code> · 세그먼트: ${{esc(d.quota_segment||'-')}}</div></div>
        <span class="badge b-info">stance: ${{esc((d.stance_summary||{{}}).adoption||'-')}}</span>
      </div>
      <div class="card" style="background:var(--panel2);margin:12px 0;font-size:13px;">
        <strong>Grounded Nemotron 프로필:</strong> ${{esc(p.persona || '')}}<br/>
        <span class="muted">${{esc(p.professional_persona || '')}}</span>
      </div>
      ${{turns}}
    `;
  }};
  D.idi.forEach((d,i) => {{
    const item = document.createElement('div');
    item.className = 'idi-item';
    item.innerHTML = `<strong>${{esc(d.interview_id)}} · ${{esc(d.persona_name)}}</strong><div class="muted">${{esc(d.quota_segment||d.stakeholder_group||'')}}</div><div style="font-size:12px;margin-top:4px;">“${{esc(d.one_liner||'')}}”</div>`;
    item.onclick = () => show(i);
    list.appendChild(item);
  }});
  show(0);
}})();

// ④ FGI Roundtable
(() => {{
  const el = document.getElementById('view-fgi');
  if (!D.fgi.length) {{ el.innerHTML = '<div class="card">기록된 FGI 세션이 없습니다.</div>'; return; }}
  el.innerHTML = D.fgi.map(s => {{
    const preMap = Object.fromEntries((s.pre_stances||[]).map(x => [x.seat, x]));
    const shifts = (s.post_stances||[]).map(ps => {{
      const pr = preMap[ps.seat] || {{}};
      return `<tr><td>${{esc(ps.seat)}}</td><td><code>${{esc(String(ps.persona_uuid||'').slice(0,10))}}</code></td><td>${{esc(pr.initial_stance||'-')}}</td><td>${{esc(ps.final_stance||'-')}}</td><td><span class="badge ${{ps.shift_driver==='group_conformity'?'b-warn':'b-info'}}">${{esc(ps.shift)}} (${{esc(ps.shift_driver)}})</span></td><td>${{esc(ps.shift_reason||'-')}}</td></tr>`;
    }}).join('');
    const rounds = (s.rounds||[]).map(r => `
      <div class="card" style="background:var(--panel2);margin-top:12px;">
        <strong>Round ${{r.round}} · 진행자: ${{esc(r.moderator_prompt)}}</strong>
        ${{(r.utterances||[]).map(u => `<div class="turn"><div class="q">${{esc(u.seat)}} ${{u.reacts_to?`(→ ${{esc(u.reacts_to)}}에 반응)`:''}}</div><div>${{esc(u.text)}}</div></div>`).join('')}}
        ${{r.moderator_memo?`<div class="muted">진행자 메모: ${{esc(r.moderator_memo)}}</div>`:''}}
      </div>`).join('');
    return `
      <div class="card" style="margin-bottom:18px;">
        <h3>${{esc(s.session_id)}} · 사전 vs 사후 입장 변화 (동조 vs 진정 변화 분리)</h3>
        <table><thead><tr><th>좌석</th><th>UUID</th><th>사전 입장</th><th>사후 입장</th><th>변화·원인</th><th>사유</th></tr></thead><tbody>${{shifts}}</tbody></table>
        ${{rounds}}
      </div>`;
  }}).join('');
}})();

// ⑤ Audit & Fact-Check
(() => {{
  const el = document.getElementById('view-audit');
  const g = D.audit.gates || {{}};
  const cards = Object.entries(g).map(([k,v]) => `
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <strong>${{esc(k)}}</strong>
        <span class="badge ${{v.pass?'b-pass':'b-fail'}}">${{v.pass?'PASS':'FAIL'}}</span>
      </div>
      <pre style="white-space:pre-wrap;font-size:12px;color:var(--muted);margin-top:8px;">${{esc(JSON.stringify(v, null, 2))}}</pre>
    </div>`).join('');
  const fcs = (D.fact_check.items || []).map(it => `<tr><td>${{esc(it.claim)}}</td><td><span class="badge ${{it.status==='확인됨'?'b-pass':it.status==='부분 확인'?'b-warn':'b-fail'}}">${{esc(it.status)}}</span></td><td>${{esc(it.source || '-')}}</td></tr>`).join('') || '<tr><td colspan="3" class="muted">팩트체크 항목 없음</td></tr>';
  el.innerHTML = `
    <div class="grid">${{cards}}</div>
    <div class="card">
      <h3>공개 자료 팩트체크 원장 (Fact-Check)</h3>
      <table><thead><tr><th>합성 응답에서 나온 주장</th><th>판정</th><th>확인한 자료</th></tr></thead><tbody>${{fcs}}</tbody></table>
    </div>
  `;
}})();
</script>
</body>
</html>
"""
    out_path = args.out or os.path.join(study_dir, "research_board.html")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)
    print(f"interactive research board rendered -> {out_path} ({os.path.getsize(out_path) // 1024}KB)")
    return 0


# ---------------------------------------------------------------------------
# 7. 선택적 로컬 LLM 실행기 (LM Studio / llama-server / Ollama — 구독제 무의존)
# ---------------------------------------------------------------------------
def _import_local_llm():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in os.sys.path:
        os.sys.path.insert(0, script_dir)
    import local_llm  # type: ignore
    return local_llm


def cmd_detect_local(args: argparse.Namespace) -> int:
    llm = _import_local_llm()
    info = llm.detect_local_llm(explicit_url=args.base_url, explicit_model=args.model)
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0 if info["available"] else 1


def cmd_run_survey(args: argparse.Namespace) -> int:
    llm = _import_local_llm()
    client = llm.LocalLLMClient(base_url=args.base_url, model=args.model)
    personas = _load_jsonl(args.personas)
    brief = open(args.brief, encoding="utf-8").read() if args.brief and os.path.exists(args.brief) else ""
    summary = open(args.opinion_summary, encoding="utf-8").read() if args.opinion_summary and os.path.exists(args.opinion_summary) else ""
    os.makedirs(args.out, exist_ok=True)
    batch_size = max(1, args.batch_size)
    total_written = 0

    for bi, start in enumerate(range(0, len(personas), batch_size), 1):
        chunk = personas[start : start + batch_size]
        compact_chunk = [
            {
                "idx": p["idx"],
                "uuid": p.get("uuid"),
                "name": p.get("persona_name"),
                "age": p.get("age"),
                "sex": p.get("sex"),
                "district": p.get("district"),
                "occupation": p.get("occupation"),
                "quota_segment": p.get("quota_segment"),
                "persona": str(p.get("persona") or "")[:320],
                "professional_persona": str(p.get("professional_persona") or "")[:240],
            }
            for p in chunk
        ]
        sys_msg = (
            "너는 한국 인구통계 기반 합성 페르소나 설문 판정기다. "
            "브리프 밖 기능을 가정하지 말고, 무관심(no)이 자연스러운 경우 억지 yes를 주지 마라. "
            "반드시 입력된 idx와 uuid를 한 글자도 바꾸지 말고 그대로 유지해 JSON 배열로만 답하라."
        )
        user_msg = (
            f"[제품/정책 사실 브리프]\n{brief[:2500]}\n\n"
            + (f"[1차 여론 분포 요약 (2차 패스)]\n{summary[:1500]}\n\n" if summary else "")
            + f"[판정 대상 페르소나 {len(chunk)}명]\n{json.dumps(compact_chunk, ensure_ascii=False)}\n\n"
            + "각 인물마다 JSON 객체 1개씩 배열로 반환하라. 필수 키: "
            + "idx, uuid, adoption(yes|maybe|no), payment(lifetime|monthly|free_ads|paid|freemium|none), "
            + "score(1-5 정수), reason(프로필 원문 요소 인용 1문장), objection(1문장 또는 null), segment"
            + (", opinion_shift(none|softened|hardened), shift_reason" if summary else "")
            + ". adoption=='no'이면 payment='none'."
        )
        arr = client.chat_json([{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}], max_tokens=2200)
        if isinstance(arr, dict) and "results" in arr:
            arr = arr["results"]
        out_path = os.path.join(args.out, f"{args.pass_name}_batch{bi}.jsonl")
        with open(out_path, "w", encoding="utf-8") as fh:
            for item in arr if isinstance(arr, list) else []:
                fh.write(json.dumps(item, ensure_ascii=False) + "\n")
                total_written += 1
        print(f"local survey {args.pass_name}_batch{bi}: wrote {len(arr) if isinstance(arr, list) else 0} rows -> {out_path}")
    print(f"local survey done: total={total_written}, model={client.model}")
    return 0


def cmd_run_idi(args: argparse.Namespace) -> int:
    llm = _import_local_llm()
    client = llm.LocalLLMClient(base_url=args.base_url, model=args.model)
    packet = json.load(open(args.packet, encoding="utf-8"))
    pref = packet["persona_ref"]
    prof = packet["profile"]
    guide = packet.get("guide") or {}
    os.makedirs(args.out, exist_ok=True)

    respondent_sys = (
        f"너는 실제 데이터셋의 합성 페르소나 '{pref['persona_name']}'({prof.get('age')}세, {prof.get('sex')}, "
        f"{prof.get('district')}, {prof.get('occupation')}) 본인이다. 1인칭 구어체로 자연스럽게 답하라. "
        "프로필에 없는 사실은 임의로 지어내지 말고 모르면 모른다고 답하라. 타인의 의견이나 가설은 알지 못한다.\n\n"
        f"[내 프로필]\n{json.dumps(prof, ensure_ascii=False)[:3500]}"
    )
    seed_qs = [q["text"] for sec in (guide.get("sections") or []) for q in (sec.get("questions") or [])]
    if not seed_qs:
        seed_qs = ["가장 최근에 관련 일을 겪으셨을 때 상황을 떠올려 주시겠어요?"]

    resp_history: List[Dict[str, str]] = [{"role": "system", "content": respondent_sys}]
    turns = []
    n_turns = max(2, min(8, args.turns))

    for t in range(1, n_turns + 1):
        if t <= len(seed_qs):
            q_text = seed_qs[t - 1]
            probe_reason = "가이드 핵심 질문"
        else:
            prev_a = turns[-1]["respondent"]
            probe = client.chat_json(
                [
                    {
                        "role": "system",
                        "content": "너는 비유도 UX 심층 면접관이다. 직전 답변의 구체 명사·혼란·우려를 파고드는 중립 꼬리 질문 1개만 JSON으로 만들어라.",
                    },
                    {
                        "role": "user",
                        "content": f"직전 답변: {prev_a}\nJSON 키: question, probe_reason",
                    },
                ],
                max_tokens=400,
            )
            q_text = str(probe.get("question") or "그때 가장 헷갈렸던 지점을 조금 더 구체적으로 들려주시겠어요?")
            probe_reason = str(probe.get("probe_reason") or "적응형 꼬리 질문")

        resp_history.append({"role": "user", "content": q_text})
        a_text = client.chat(resp_history, max_tokens=600)
        resp_history.append({"role": "assistant", "content": a_text})
        turns.append({"turn": t, "interviewer": q_text, "respondent": a_text, "probe_reason": probe_reason, "codes": []})

    # 인라인 정성 코딩 + 요약 추출
    coded = client.chat_json(
        [
            {
                "role": "system",
                "content": (
                    "인터뷰 녹취를 정성 코딩하라. quote는 반드시 응답자 발화에 그대로 등장하는 부분 문자열이어야 한다. "
                    "JSON 키: one_liner, turn_codes([{turn, codes:[{type,label,quote}]}]), "
                    "stance_summary({adoption, conditions, dealbreakers, ungrounded_assumptions})"
                ),
            },
            {"role": "user", "content": json.dumps(turns, ensure_ascii=False)[:6000]},
        ],
        max_tokens=1600,
    )
    tc_map = {int(x["turn"]): x.get("codes") or [] for x in (coded.get("turn_codes") or []) if "turn" in x}
    for tr in turns:
        tr["codes"] = tc_map.get(tr["turn"], [])

    transcript = {
        "interview_id": packet["interview_id"],
        "persona_idx": pref["idx"],
        "persona_uuid": pref["uuid"],
        "persona_name": pref["persona_name"],
        "quota_segment": pref.get("quota_segment"),
        "stakeholder_group": pref.get("stakeholder_group", "primary"),
        "model": client.model,
        "one_liner": coded.get("one_liner") or turns[0]["respondent"][:80],
        "turns": turns,
        "stance_summary": coded.get("stance_summary") or {"adoption": "maybe", "conditions": [], "dealbreakers": [], "ungrounded_assumptions": []},
    }
    out_path = os.path.join(args.out, f"{packet['interview_id']}.json")
    _write_json(out_path, transcript)
    print(f"local IDI complete: {packet['interview_id']} ({len(turns)} turns, model={client.model}) -> {out_path}")
    return 0


def cmd_live_idi(args: argparse.Namespace) -> int:
    llm = _import_local_llm()
    client = llm.LocalLLMClient(base_url=args.base_url, model=args.model)
    packet = json.load(open(args.packet, encoding="utf-8"))
    pref = packet["persona_ref"]
    prof = packet["profile"]
    os.makedirs(args.out, exist_ok=True)

    print(f"=== 라이브 IDI 시작: {packet['interview_id']} · {pref['persona_name']} ({prof.get('age')}세·{prof.get('sex')}·{prof.get('district')}) ===")
    print(f"직업: {prof.get('occupation')} | 모델: {client.model} | 종료: /exit\n")

    history = [
        {
            "role": "system",
            "content": (
                f"너는 합성 페르소나 '{pref['persona_name']}' 본인이다. 1인칭 한국어 구어체로 진솔하게 답하되, "
                "프로필에 없는 사실은 임의로 단정하지 말고 모르면 모른다고 답하라.\n\n"
                f"[프로필]\n{json.dumps(prof, ensure_ascii=False)[:3500]}"
            ),
        }
    ]
    turns = []
    t = 0
    while True:
        try:
            q = input("진행자> ").strip()
        except EOFError:
            break
        if not q or q in ("/exit", "/quit"):
            break
        t += 1
        history.append({"role": "user", "content": q})
        a = client.chat(history, max_tokens=600)
        history.append({"role": "assistant", "content": a})
        print(f"\n{pref['persona_name']}> {a}\n")
        turns.append({"turn": t, "interviewer": q, "respondent": a, "probe_reason": "라이브 질문", "codes": []})

    out_path = os.path.join(args.out, f"{packet['interview_id']}-LIVE.json")
    _write_json(
        out_path,
        {
            "interview_id": f"{packet['interview_id']}-LIVE",
            "persona_idx": pref["idx"],
            "persona_uuid": pref["uuid"],
            "persona_name": pref["persona_name"],
            "quota_segment": pref.get("quota_segment"),
            "stakeholder_group": pref.get("stakeholder_group", "primary"),
            "model": client.model,
            "one_liner": turns[0]["respondent"][:80] if turns else "",
            "turns": turns,
            "stance_summary": {"adoption": "maybe", "conditions": [], "dealbreakers": [], "ungrounded_assumptions": []},
        },
    )
    print(f"라이브 IDI 녹취 저장 완료 -> {out_path}")
    return 0


def cmd_run_fgi(args: argparse.Namespace) -> int:
    llm = _import_local_llm()
    client = llm.LocalLLMClient(base_url=args.base_url, model=args.model)
    session = json.load(open(args.session, encoding="utf-8"))
    participants = session["participants"]
    os.makedirs(args.out, exist_ok=True)

    # Round 0: 완전 격리 사전 블라인드 입장
    pre_stances = []
    for pt in participants:
        st = client.chat_json(
            [
                {
                    "role": "system",
                    "content": "너는 토론 전 독립 응답자다. 다른 참여자 의견을 보지 않은 상태에서 초기 입장을 JSON으로 답하라.",
                },
                {
                    "role": "user",
                    "content": (
                        f"주제: {session.get('topic')}\n프로필: {json.dumps(pt['profile'], ensure_ascii=False)[:2200]}\n"
                        "JSON 키: initial_stance(yes|maybe|no), initial_concern(1문장)"
                    ),
                },
            ],
            max_tokens=300,
        )
        pre_stances.append(
            {
                "seat": pt["seat"],
                "persona_idx": pt["persona_idx"],
                "persona_uuid": pt["persona_uuid"],
                "initial_stance": st.get("initial_stance", "maybe"),
                "initial_concern": st.get("initial_concern", ""),
            }
        )

    # Round 1-3: 모더레이터 진행 라운드
    rounds_out = []
    transcript_log = ""
    prompts = [
        "해법 이야기는 나중에 하고, 각자 가장 최근에 이 문제를 겪으셨던 구체적인 장면부터 한 분씩 들려주시겠어요?",
        "방금 나온 경험 중 서로 다른 지점이 보입니다. 왜 다르게 겪으셨는지, 상대방 의견 중 본인 현실과 안 맞는 부분을 짚어 주세요.",
        "대안 3종(안내·체크리스트 우선 / AI 검토 후 본인 확인 / 사람 상담 병행)을 두고, 절대 수용 못 할 거부선과 최소 조건을 말씀해 주세요.",
    ]
    for r_idx, m_prompt in enumerate(prompts, 1):
        utts = []
        for pt in participants:
            ans = client.chat(
                [
                    {
                        "role": "system",
                        "content": (
                            f"너는 FGI 좌석 {pt['seat']}({pt['persona_name']}, {pt['age']}세, {pt['occupation']})이다. "
                            "다수에 무조건 동조하지 말고 네 프로필의 생활 맥락과 다르면 솔직히 반박하라. 2-3문장으로 말하라."
                        ),
                    },
                    {
                        "role": "user",
                        "content": (
                            f"[이전 토론]\n{transcript_log[-2500:]}\n\n"
                            f"[진행자 Round {r_idx} 질문]\n{m_prompt}\n\n"
                            f"[내 프로필 요약]\n{str(pt['profile'].get('persona') or '')[:400]}"
                        ),
                    },
                ],
                max_tokens=350,
            )
            utts.append(
                {
                    "seat": pt["seat"],
                    "persona_idx": pt["persona_idx"],
                    "persona_uuid": pt["persona_uuid"],
                    "text": ans,
                    "reacts_to": utts[-1]["seat"] if utts and r_idx >= 2 else None,
                }
            )
            transcript_log += f"\n{pt['seat']}({pt['persona_name']}): {ans}"
        rounds_out.append({"round": r_idx, "moderator_prompt": m_prompt, "utterances": utts, "moderator_memo": f"Round {r_idx} 완료"})

    # Round 4: 사후 개별 디브리핑
    post_stances = []
    pre_map = {x["seat"]: x for x in pre_stances}
    for pt in participants:
        ps = client.chat_json(
            [
                {
                    "role": "system",
                    "content": "토론 직후 개별 디브리핑이다. 초기 입장과 비교해 실제 변화 여부와 원인을 솔직히 JSON으로 답하라.",
                },
                {
                    "role": "user",
                    "content": (
                        f"초기 입장: {json.dumps(pre_map[pt['seat']], ensure_ascii=False)}\n"
                        f"토론 요약:\n{transcript_log[-2500:]}\n"
                        "JSON 키: final_stance(yes|maybe|no), shift(none|softened|hardened|reversed), "
                        "shift_driver(genuine_new_info|group_conformity|none), shift_reason"
                    ),
                },
            ],
            max_tokens=350,
        )
        post_stances.append(
            {
                "seat": pt["seat"],
                "persona_idx": pt["persona_idx"],
                "persona_uuid": pt["persona_uuid"],
                "final_stance": ps.get("final_stance", pre_map[pt["seat"]]["initial_stance"]),
                "shift": ps.get("shift", "none"),
                "shift_driver": ps.get("shift_driver", "none"),
                "shift_reason": ps.get("shift_reason", ""),
            }
        )

    out_doc = {
        "session_id": session["session_id"],
        "model": client.model,
        "pre_stances": pre_stances,
        "rounds": rounds_out,
        "post_stances": post_stances,
        "emergent_fault_lines": [f"토론 기반 쟁점 ({session.get('topic')})"],
        "consensus_conditions": ["최종 본인 확인 및 책임선 명시"],
    }
    out_path = os.path.join(args.out, f"{session['session_id']}.json")
    _write_json(out_path, out_doc)
    print(f"local FGI complete: {session['session_id']} ({len(participants)} panelists, model={client.model}) -> {out_path}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description="Decision-based IDI/FGI/Anti-Trap Synthetic Research Harness")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init-study")
    p_init.add_argument("--study-dir", required=True)
    p_init.add_argument("--study-id", required=True)
    p_init.add_argument("--decision", default="")
    p_init.add_argument("--owner", default="")

    p_lint = sub.add_parser("lint-guide")
    p_lint.add_argument("--guide", required=True)
    p_lint.add_argument("--hypotheses", default=None)
    p_lint.add_argument("--out", default=None)

    p_idi = sub.add_parser("prepare-idi")
    p_idi.add_argument("--personas", required=True)
    p_idi.add_argument("--guide", default=None)
    p_idi.add_argument("--n", type=int, default=6)
    p_idi.add_argument("--idxs", default=None, help="직접 지정할 표본 idx 목록 (쉼표 구분)")
    p_idi.add_argument("--out", required=True)

    p_fgi = sub.add_parser("prepare-fgi")
    p_fgi.add_argument("--personas", required=True)
    p_fgi.add_argument("--guide", default=None)
    p_fgi.add_argument("--size", type=int, default=6)
    p_fgi.add_argument("--session-id", default="FGI-01")
    p_fgi.add_argument("--topic", default="")
    p_fgi.add_argument("--idxs", default=None)
    p_fgi.add_argument("--out", required=True)

    p_aud = sub.add_parser("audit")
    p_aud.add_argument("--study-dir", required=True)
    p_aud.add_argument("--personas", required=True)

    p_brd = sub.add_parser("render-board")
    p_brd.add_argument("--study-dir", required=True)
    p_brd.add_argument("--personas", required=True)
    p_brd.add_argument("--out", default=None)

    p_det = sub.add_parser("detect-local")
    p_det.add_argument("--base-url", default=None)
    p_det.add_argument("--model", default=None)

    p_rs = sub.add_parser("run-survey")
    p_rs.add_argument("--personas", required=True)
    p_rs.add_argument("--brief", required=True)
    p_rs.add_argument("--out", required=True)
    p_rs.add_argument("--pass-name", default="pass1")
    p_rs.add_argument("--opinion-summary", default=None)
    p_rs.add_argument("--batch-size", type=int, default=5)
    p_rs.add_argument("--base-url", default=None)
    p_rs.add_argument("--model", default=None)

    p_ri = sub.add_parser("run-idi")
    p_ri.add_argument("--packet", required=True)
    p_ri.add_argument("--out", required=True)
    p_ri.add_argument("--turns", type=int, default=5)
    p_ri.add_argument("--base-url", default=None)
    p_ri.add_argument("--model", default=None)

    p_li = sub.add_parser("live-idi")
    p_li.add_argument("--packet", required=True)
    p_li.add_argument("--out", required=True)
    p_li.add_argument("--base-url", default=None)
    p_li.add_argument("--model", default=None)

    p_rf = sub.add_parser("run-fgi")
    p_rf.add_argument("--session", required=True)
    p_rf.add_argument("--out", required=True)
    p_rf.add_argument("--base-url", default=None)
    p_rf.add_argument("--model", default=None)

    args = ap.parse_args()
    handlers = {
        "init-study": cmd_init_study,
        "lint-guide": cmd_lint_guide,
        "prepare-idi": cmd_prepare_idi,
        "prepare-fgi": cmd_prepare_fgi,
        "audit": cmd_audit,
        "render-board": cmd_render_board,
        "detect-local": cmd_detect_local,
        "run-survey": cmd_run_survey,
        "run-idi": cmd_run_idi,
        "live-idi": cmd_live_idi,
        "run-fgi": cmd_run_fgi,
    }
    rc = handlers[args.cmd](args)
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
