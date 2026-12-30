"""End-to-end & deterministic test suite for persona-lightsim v2 (Survey · IDI · FGI · 6-Gate · Local SQLite Pack)."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / ".claude" / "skills"

SAMPLER = SKILLS_DIR / "persona-research" / "scripts" / "sample_personas.py"
AGGREGATOR = SKILLS_DIR / "persona-lightsim" / "scripts" / "aggregate_judgments.py"
HARNESS = SKILLS_DIR / "persona-lightsim" / "scripts" / "interview_harness.py"
PACK_BUILDER = SKILLS_DIR / "persona-lightsim" / "scripts" / "build_opencrab_pack.py"
LOCAL_LLM = SKILLS_DIR / "persona-lightsim" / "scripts" / "local_llm.py"


def _find_pyarrow_cmd() -> list[str] | None:
    venv_py = REPO_ROOT / "data" / ".venv-personas" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if venv_py.exists():
        return [str(venv_py)]
    try:
        import pyarrow  # noqa: F401
        return [sys.executable]
    except ImportError:
        pass
    if shutil.which("uv"):
        return ["uv", "run", "--with", "pyarrow", "python3"]
    return None


def run_py(script: Path, args: list[str], use_pyarrow: bool = False) -> subprocess.CompletedProcess:
    if use_pyarrow:
        runner = _find_pyarrow_cmd()
        if not runner:
            raise unittest.SkipTest("pyarrow not available (create venv via `python3 scripts/setup_data.py --venv-only` or install uv)")
        cmd = [*runner, str(script), *args]
    else:
        cmd = [sys.executable, str(script), *args]
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _make_synthetic_26col_personas(n_young: int = 8, n_senior: int = 8) -> list[dict]:
    rows: list[dict] = []
    districts = ["강남구", "마포구", "분당구", "해운대구", "수성구", "유성구", "연수구", "전주시"]
    for i in range(n_young):
        rows.append(
            {
                "idx": len(rows),
                "uuid": f"11111111-1111-4111-8111-{i:012d}",
                "persona_name": f"김민수{i}",
                "quota_segment": "Q_YOUNG_SELLER",
                "stakeholder_group": "citizen",
                "sex": "여성" if i % 2 else "남성",
                "age": 28 + i * 3,
                "marital_status": "미혼",
                "education_level": "대졸",
                "occupation": "온라인 판매 사업자" if i % 2 == 0 else "카페 조리·운영자",
                "province": "서울특별시" if i < 4 else "경기도",
                "district": districts[i % len(districts)],
                "country": "대한민국",
                "family_type": "1인 가구",
                "housing_type": "오피스텔",
                "persona": f"김민수{i}는 {districts[i % len(districts)]}에서 소규모 매장을 운영하는 성실한 사업자다.",
                "professional_persona": "스마트폰으로 재고와 주문을 관리하며 서류 절차 간소화에 관심이 많다.",
                "family_persona": "독립 생활을 하며 주말에 가족과 연락한다.",
                "arts_persona": "사진 촬영을 즐긴다.",
                "sports_persona": "주 3회 러닝을 한다.",
                "travel_persona": "연 2회 국내 소도시 여행을 다닌다.",
                "culinary_persona": "간편 건강식을 직접 만든다.",
                "cultural_background": "도시 직장 경험 후 창업한 세대다.",
                "hobbies_and_interests_list": "러닝, 사진, 카페 투어",
                "skills_and_expertise_list": "스마트스토어 운영, 고객 응대",
                "career_goals_and_ambitions": "매장 2호점 확장",
            }
        )
    for i in range(n_senior):
        rows.append(
            {
                "idx": len(rows),
                "uuid": f"22222222-2222-4222-8222-{i:012d}",
                "persona_name": f"박영희{i}",
                "quota_segment": "Q_SENIOR",
                "stakeholder_group": "citizen",
                "sex": "여성" if i % 2 == 0 else "남성",
                "age": 58 + i * 2,
                "marital_status": "기혼",
                "education_level": "고졸",
                "occupation": "자영업자" if i % 2 == 0 else "은퇴자",
                "province": "부산광역시" if i < 4 else "대구광역시",
                "district": districts[i % len(districts)],
                "country": "대한민국",
                "family_type": "부부 가구",
                "housing_type": "아파트",
                "persona": f"박영희{i}는 {districts[i % len(districts)]}에 오래 거주하며 주민센터 방문을 선호한다.",
                "professional_persona": "대면 상담과 전화 확인을 통해 일을 처리하는 데 익숙하다.",
                "family_persona": "배우자와 함께 지내며 자녀와 주말 식사를 한다.",
                "arts_persona": "전통 음악 감상을 좋아한다.",
                "sports_persona": "아침 산책을 매일 한다.",
                "travel_persona": "온천과 산악 여행을 선호한다.",
                "culinary_persona": "집밥과 제철 반찬을 만든다.",
                "cultural_background": "오프라인 신뢰 관계를 중시한다.",
                "hobbies_and_interests_list": "등산, 원예, 독서",
                "skills_and_expertise_list": "매장 관리, 회계 장부",
                "career_goals_and_ambitions": "안정적인 노후 생활",
            }
        )
    return rows


class PersonaHarnessV2Test(unittest.TestCase):
    def test_01_local_llm_think_strip_and_json_parse(self) -> None:
        sys.path.insert(0, str(LOCAL_LLM.parent))
        import local_llm  # type: ignore

        raw = '<think>internal reasoning...</think>\n```json\n{"adoption": "no", "score": 2}\n```'
        parsed = local_llm.extract_json_payload(raw)
        self.assertEqual(parsed, {"adoption": "no", "score": 2})

    def test_02_guide_linter_rejects_bad_and_passes_clean(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_guide = Path(td) / "bad_guide.json"
            bad_guide.write_text(
                json.dumps(
                    {
                        "solution_alternatives": ["AI 단독 자동화"],
                        "sections": [
                            {
                                "stage": "1",
                                "questions": [
                                    {"id": "Q1", "text": "이 AI 서비스가 훨씬 편하지 않나요? 다른 시민들도 좋다고 말했는데 동의하시죠?"}
                                ],
                            }
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            bad_hyps = Path(td) / "bad_hyps.json"
            bad_hyps.write_text(json.dumps({"hypotheses": [{"id": "H1", "statement": "테스트", "falsify_if": ""}]}), encoding="utf-8")
            res = run_py(HARNESS, ["lint-guide", "--guide", str(bad_guide), "--hypotheses", str(bad_hyps)])
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("NO_RECENT_EXPERIENCE_OPENER", res.stdout)
            self.assertIn("INSUFFICIENT_ALTERNATIVES", res.stdout)
            self.assertIn("LEADING_QUESTION", res.stdout)
            self.assertIn("MISSING_FALSIFY_CRITERION", res.stdout)

    def test_03_convergence_detector_catches_templated_responses(self) -> None:
        sys.path.insert(0, str(AGGREGATOR.parent))
        import aggregate_judgments  # type: ignore

        templated = [{"idx": i, "reason": "반복 입력과 순차 대기 때문에 매우 불편합니다"} for i in range(10)]
        res = aggregate_judgments.compute_convergence(templated)
        self.assertTrue(res["warning"], "Templated synthetic answers must trigger convergence warning")
        self.assertGreaterEqual(res["mean_jaccard"], 0.9)

    def test_04_hf_subfolder_and_case_insensitive_sampler(self) -> None:
        runner = _find_pyarrow_cmd()
        if not runner:
            self.skipTest("pyarrow not available")

        with tempfile.TemporaryDirectory() as td:
            base = Path(td) / "byo_nemotron"
            # Simulate direct `hf download nvidia/Nemotron-Personas-Korea --local-dir Nemotron-Personas-Korea`
            hf_data_dir = base / "Nemotron-Personas-Korea" / "data"
            hf_data_dir.mkdir(parents=True)
            rows = _make_synthetic_26col_personas(8, 8)
            raw_json = Path(td) / "rows.json"
            raw_json.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")

            writer_code = (
                "import json, sys, pyarrow as pa, pyarrow.parquet as pq; "
                "rows = json.load(open(sys.argv[1], encoding='utf-8')); "
                "pq.write_table(pa.Table.from_pylist(rows), sys.argv[2])"
            )
            mk = subprocess.run(
                [*runner, "-c", writer_code, str(raw_json), str(hf_data_dir / "train-00000-of-00001.parquet")],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(mk.returncode, 0, mk.stderr)

            quota_path = Path(td) / "quota.json"
            quota_path.write_text(
                json.dumps(
                    {
                        "study_name": "byo_korea",
                        "country": "korea",
                        "quotas": [
                            {"id": "Q_YOUNG", "label": "<55", "n": 4, "filters": {"age_max": 54, "housing_type": "오피스텔"}},
                            {"id": "Q_SENIOR", "label": "55+", "n": 4, "filters": {"age_min": 55}},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            out_dir = Path(td) / "sampled"
            res = run_py(
                SAMPLER,
                ["--base", str(base), "--quota-spec", str(quota_path), "--seed", "42", "--full", "--out", str(out_dir)],
                use_pyarrow=True,
            )
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            sampled = [json.loads(line) for line in (out_dir / "byo_korea.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            self.assertEqual(len(sampled), 8)
            for col in ("uuid", "family_persona", "housing_type", "idx", "persona_name", "quota_segment"):
                self.assertIn(col, sampled[0])

    def test_05_full_deterministic_v2_e2e_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            study = Path(td) / "study"

            # 1) init-study & clean guide lint
            r_init = run_py(
                HARNESS,
                [
                    "init-study",
                    "--study-dir",
                    str(study),
                    "--study-id",
                    "pilot-e2e",
                    "--decision",
                    "1단계에서 AI 자동접수보다 절차 판별 안내를 먼저 출시할 것인가?",
                    "--owner",
                    "제품 기획팀",
                ],
            )
            self.assertEqual(r_init.returncode, 0, r_init.stderr)
            r_lint = run_py(
                HARNESS,
                ["lint-guide", "--guide", str(study / "guide.json"), "--hypotheses", str(study / "hypotheses.json")],
            )
            self.assertEqual(r_lint.returncode, 0, r_lint.stdout + r_lint.stderr)

            # 2) Write grounded 26-col persona sample JSONL
            personas = _make_synthetic_26col_personas(8, 8)
            personas_jsonl = study / "personas" / "korea_pilot.jsonl"
            personas_jsonl.parent.mkdir(parents=True, exist_ok=True)
            personas_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in personas) + "\n", encoding="utf-8")

            # 3) Aggregate with Simpson's paradox split (55+ rejects, <55 accepts)
            young_reasons = [
                "야간 상품 등록 중 서류 누락을 미리 알 수 있어 매력적임",
                "업종명 구분이 헷갈려 체크리스트부터 자동 정리되면 유용함",
                "구청 두 번 오가는 시간 비용이 아까워 사전 판별 기능을 선호함",
                "식품 품목 추가 시 신고 요건을 한 화면에서 보고 싶어함",
                "스마트폰으로 빠르게 확인한 뒤 최종 접수만 직접 누르고 싶음",
                "세무·위생 절차가 흩어져 있어 순서 안내가 가장 절실함",
                "초기 창업 준비 중 보완 요청 지연 월세 손실을 줄이고 싶음",
                "카페 댓글 대신 공식 근거 조항이 보이면 신뢰 가능함",
            ]
            senior_reasons = [
                "화면 글씨가 작고 용어가 낯설어 주민센터 방문이 편함",
                "잘못 눌러 과태료나 불이익이 생길까 봐 자동 접수가 불안함",
                "전화 상담으로 담당자 목소리를 직접 들어야 안심이 됨",
                "복잡한 인증서와 앱 설치 과정 자체가 큰 장벽으로 작용함",
                "가족 도움 없이는 온라인 신청서를 끝까지 채우기 버거움",
                "예전 방식대로 서류 챙겨 창구에서 확인받는 습관이 익숙함",
                "AI가 틀렸을 때 누가 책임지는지 불명확해 맡기기 어려움",
                "디지털 기기보다 가까운 동네 행정복지센터 안내가 훨씬 빠름",
            ]
            j_path = study / "judgments" / "pass1_batch1.jsonl"
            y_i = s_i = 0
            with open(j_path, "w", encoding="utf-8") as fh:
                for p in personas:
                    is_senior = int(p["age"]) >= 55
                    if is_senior:
                        reason_txt = f"{p['district']} {p['age']}세 — {senior_reasons[s_i % len(senior_reasons)]}"
                        s_i += 1
                    else:
                        reason_txt = f"{p['district']} {p['age']}세 — {young_reasons[y_i % len(young_reasons)]}"
                        y_i += 1
                    fh.write(
                        json.dumps(
                            {
                                "idx": p["idx"],
                                "uuid": p["uuid"],
                                "adoption": "no" if is_senior else "yes",
                                "payment": "none" if is_senior else "lifetime",
                                "score": 1 if is_senior else 4,
                                "preferred_solution": "사람 상담" if is_senior else "AI 검토",
                                "reason": reason_txt,
                                "objection": "오류 시 책임 불명확" if is_senior else None,
                                "segment": p["quota_segment"],
                            },
                            ensure_ascii=False,
                        )
                        + "\n"
                    )

            r_agg = run_py(
                AGGREGATOR,
                [
                    "--judgments",
                    str(study / "judgments"),
                    "--pass-name",
                    "pass1",
                    "--personas",
                    str(personas_jsonl),
                    "--hypotheses",
                    str(study / "hypotheses.json"),
                    "--out",
                    str(study / "aggregate"),
                    "--expected-n",
                    "16",
                ],
            )
            self.assertEqual(r_agg.returncode, 0, r_agg.stdout + r_agg.stderr)
            agg = json.loads((study / "aggregate" / "pass1_aggregate.json").read_text(encoding="utf-8"))
            self.assertEqual(agg["id_violation_count"], 0)
            self.assertTrue(any(al["axis"] == "age_band" for al in agg["divergence_alerts"]))

            # 3b) Fabricated UUID MUST FAIL gate
            bad_j_dir = Path(td) / "bad_judg"
            bad_j_dir.mkdir()
            (bad_j_dir / "pass1_batch1.jsonl").write_text(
                json.dumps(
                    {
                        "idx": personas[0]["idx"],
                        "uuid": "FAKE-FABRICATED-UUID-999",
                        "adoption": "yes",
                        "payment": "lifetime",
                        "reason": "test",
                        "objection": None,
                        "segment": "S",
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            r_bad = run_py(
                AGGREGATOR,
                ["--judgments", str(bad_j_dir), "--pass-name", "pass1", "--personas", str(personas_jsonl), "--out", str(Path(td) / "bad_agg")],
            )
            self.assertNotEqual(r_bad.returncode, 0, "Fabricated UUID must fail gate")

            # 4) prepare-idi & prepare-fgi + grounded transcripts
            self.assertEqual(
                run_py(HARNESS, ["prepare-idi", "--personas", str(personas_jsonl), "--guide", str(study / "guide.json"), "--n", "4", "--out", str(study / "idi" / "packets")]).returncode,
                0,
            )
            self.assertEqual(
                run_py(HARNESS, ["prepare-fgi", "--personas", str(personas_jsonl), "--guide", str(study / "guide.json"), "--size", "6", "--out", str(study / "fgi" / "sessions")]).returncode,
                0,
            )

            p0, p8 = personas[0], personas[8]
            (study / "idi" / "transcripts" / "IDI-01.json").write_text(
                json.dumps(
                    {
                        "interview_id": "IDI-01",
                        "persona_idx": p0["idx"],
                        "persona_uuid": p0["uuid"],
                        "persona_name": p0["persona_name"],
                        "quota_segment": p0["quota_segment"],
                        "stakeholder_group": "citizen",
                        "one_liner": "업종 이름이 너무 헷갈려서 한참 헤맸어요.",
                        "turns": [
                            {
                                "turn": 1,
                                "interviewer": "가장 최근에 관련 절차를 겪으셨을 때를 떠올려 주시겠어요?",
                                "respondent": f"{p0['district']}에서 일하면서 업종 이름이 너무 헷갈려서 한참 헤맸어요. 마지막 버튼은 제가 직접 확인하고 누르고 싶습니다.",
                                "probe_reason": "최근 경험 회상",
                                "codes": [
                                    {"type": "code", "label": "업종명 혼란", "quote": "업종 이름이 너무 헷갈려서 한참 헤맸어요"},
                                    {"type": "caution", "label": "본인 최종 확인 요구", "quote": "마지막 버튼은 제가 직접 확인하고 누르고 싶습니다"},
                                ],
                            }
                        ],
                        "stance_summary": {"adoption": "maybe", "conditions": ["근거 조항 표시"], "dealbreakers": ["자동 대리 접수"], "ungrounded_assumptions": []},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            (study / "idi" / "transcripts" / "IDI-02.json").write_text(
                json.dumps(
                    {
                        "interview_id": "IDI-02",
                        "persona_idx": p8["idx"],
                        "persona_uuid": p8["uuid"],
                        "persona_name": p8["persona_name"],
                        "quota_segment": p8["quota_segment"],
                        "stakeholder_group": "citizen",
                        "one_liner": "전화로 사람한테 물어보는 게 마음 편합니다.",
                        "turns": [
                            {
                                "turn": 1,
                                "interviewer": "가장 최근에 민원을 처리하셨을 때 어떻게 진행하셨나요?",
                                "respondent": f"{p8['district']} 주민센터에 직접 가거나 전화로 사람한테 물어보는 게 마음 편합니다. 컴퓨터 화면은 글씨가 작고 틀리면 겁나요.",
                                "probe_reason": "채널 선호 확인",
                                "codes": [{"type": "caution", "label": "대면·전화 선호", "quote": "전화로 사람한테 물어보는 게 마음 편합니다"}],
                            }
                        ],
                        "stance_summary": {"adoption": "no", "conditions": ["전화 상담 병행"], "dealbreakers": ["AI 단독 창구"], "ungrounded_assumptions": []},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            fgi_session = json.loads((study / "fgi" / "sessions" / "FGI-01.json").read_text(encoding="utf-8"))
            pts = fgi_session["participants"]
            fgi_lines = [
                "온라인 몰 첫 개설 당시 통신판매업 신고 순서가 헷갈려 이틀 넘게 검색했습니다.",
                "카페 영업신고증 서류가 구청마다 안내가 조금씩 달라 전화를 세 번 돌렸습니다.",
                "주말 저녁에 서류 준비하다가 위생교육 수료증이 빠진 걸 뒤늦게 알아차렸습니다.",
                "창구 직원 설명을 직접 듣고 도장 찍어야 마음이 놓이지 화면만 보고는 불안합니다.",
                "스마트폰 글자가 작아 자녀 도움 없이는 인증 단계를 통과하기가 버겁습니다.",
                "자동 제출이 틀렸을 때 과태료를 누가 부담하는지 명확해야 검토라도 해볼 겁니다.",
            ]
            (study / "fgi" / "transcripts" / "FGI-01.json").write_text(
                json.dumps(
                    {
                        "session_id": "FGI-01",
                        "pre_stances": [
                            {"seat": pt["seat"], "persona_idx": pt["persona_idx"], "persona_uuid": pt["persona_uuid"], "initial_stance": "no" if int(pt["age"]) >= 55 else "maybe", "initial_concern": "오류 책임"}
                            for pt in pts
                        ],
                        "rounds": [
                            {
                                "round": 1,
                                "moderator_prompt": "최근 경험 공유",
                                "utterances": [
                                    {"seat": pt["seat"], "persona_idx": pt["persona_idx"], "persona_uuid": pt["persona_uuid"], "text": fgi_lines[i % len(fgi_lines)], "reacts_to": None}
                                    for i, pt in enumerate(pts)
                                ],
                                "moderator_memo": "세대별 채널 선호 뚜렷",
                            }
                        ],
                        "post_stances": [
                            {
                                "seat": pt["seat"],
                                "persona_idx": pt["persona_idx"],
                                "persona_uuid": pt["persona_uuid"],
                                "final_stance": "maybe" if i == 0 else ("no" if int(pt["age"]) >= 55 else "yes"),
                                "shift": "softened" if i == 0 else "none",
                                "shift_driver": "genuine_new_info" if i == 0 else "none",
                                "shift_reason": "근거 조항과 본인 확인 단계가 있다면 검토 가능" if i == 0 else "기존 입장 유지",
                            }
                            for i, pt in enumerate(pts)
                        ],
                        "emergent_fault_lines": ["55세 이상 대면 상담 필수 vs 55세 미만 체크리스트·AI 검토 선호"],
                        "consensus_conditions": ["최종 접수 버튼 본인 클릭", "오안내 책임 주체 명시"],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            dec = json.loads((study / "decision.json").read_text(encoding="utf-8"))
            dec["after_decision_candidate"] = "절차 판별 안내 + 사람 상담 병행 우선"
            dec["next_real_validations"] = [{"question": "55세 이상 실제 사용성 테스트", "method": "프로토타입 UT 8명", "hypothesis": "H1"}]
            (study / "decision.json").write_text(json.dumps(dec, ensure_ascii=False, indent=2), encoding="utf-8")
            (study / "fact_check.json").write_text(
                json.dumps({"items": [{"claim": "판매자 등록 시 식품 신고 별도 필요", "status": "부분 확인", "source": "공개 Q&A"}]}, ensure_ascii=False),
                encoding="utf-8",
            )

            # 5) 6-gate audit MUST PASS
            r_aud = run_py(HARNESS, ["audit", "--study-dir", str(study), "--personas", str(personas_jsonl)])
            self.assertEqual(r_aud.returncode, 0, r_aud.stdout + r_aud.stderr)
            aud = json.loads((study / "audit" / "audit_report.json").read_text(encoding="utf-8"))
            self.assertEqual(aud["overall_gate"], "PASS")
            self.assertTrue(aud["gates"]["G1_uuid_integrity"]["pass"])
            self.assertTrue(aud["gates"]["G2_quote_grounding"]["pass"])
            self.assertTrue(aud["gates"]["G6_epistemic_and_factcheck"]["pass"])

            # 6) Local SQLite knowledge pack build + all 8 SQL queries
            (study / "brief.md").write_text("# 파일럿 브리프\n절차 판별 안내 시제품", encoding="utf-8")
            (study / "cards.json").write_text(
                json.dumps(
                    {
                        "cards": [
                            {
                                "card_id": "kr-young-seller",
                                "segment": "Q_YOUNG_SELLER",
                                "size_pct": 50.0,
                                "country": "korea",
                                "immutable": {"label": "55세 미만 판매·서비스", "demographics": "25-54세", "narrative": "현장 실무 중심"},
                                "evidence": [{"persona_idx": p0["idx"], "persona_uuid": p0["uuid"], "quote": p0["persona"][:40], "field": "persona"}],
                                "judgment": {"adoption": "yes", "payment": "lifetime", "key_reason": "시간 절약", "key_objection": "오류 책임", "opinion_shift": "none"},
                            }
                        ]
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            pack_db = study / "persona_pack.sqlite3"
            r_pk = run_py(
                PACK_BUILDER,
                [
                    "build",
                    "--cards",
                    str(study / "cards.json"),
                    "--brief",
                    str(study / "brief.md"),
                    "--brief-id",
                    "pilot-e2e",
                    "--study-dir",
                    str(study),
                    "--pack",
                    str(pack_db),
                ],
            )
            self.assertEqual(r_pk.returncode, 0, r_pk.stdout + r_pk.stderr)
            for qname, extra in [
                ("payment_segments", []),
                ("top_objections", []),
                ("card_evidence", ["--card", "kr-young-seller"]),
                ("hypothesis_signals", []),
                ("idi_codes", []),
                ("fgi_shifts", []),
                ("fact_checks", []),
                ("study_overview", []),
            ]:
                rq = run_py(PACK_BUILDER, ["query", "--pack", str(pack_db), "--q", qname, *extra])
                self.assertEqual(rq.returncode, 0, f"query {qname} failed: {rq.stderr}")

            # 7) Offline interactive HTML board
            r_brd = run_py(HARNESS, ["render-board", "--study-dir", str(study), "--personas", str(personas_jsonl)])
            self.assertEqual(r_brd.returncode, 0, r_brd.stderr)
            html_file = study / "research_board.html"
            self.assertTrue(html_file.exists())
            html_txt = html_file.read_text(encoding="utf-8")
            self.assertIn("합성 응답 · 검증 전 가설", html_txt)
            self.assertIn("합성 진술 의향 vs 실제 시장 구매율 분리 원장", html_txt)
            self.assertIn("IDI-01", html_txt)
            self.assertIn("FGI-01", html_txt)

    def test_06_strict_missing_uuid_missing_row_duplicate_and_conversion_separation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            personas = _make_synthetic_26col_personas(2, 2)  # 4 personas (idx 0..3)
            p_jsonl = root / "personas.jsonl"
            p_jsonl.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in personas) + "\n", encoding="utf-8")

            def _valid_row(p: dict) -> dict:
                return {
                    "idx": p["idx"],
                    "uuid": p["uuid"],
                    "adoption": "yes",
                    "payment": "monthly",
                    "score": 4,
                    "reason": f"{p['district']} {p['occupation']} 맥락에서 유용함",
                    "objection": None,
                    "segment": p["quota_segment"],
                }

            # Case A: Missing UUID on 1 row MUST FAIL
            d_no_uuid = root / "no_uuid"
            d_no_uuid.mkdir()
            rows_a = [_valid_row(p) for p in personas]
            del rows_a[1]["uuid"]
            (d_no_uuid / "pass1_b1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows_a) + "\n", encoding="utf-8")
            ra = run_py(AGGREGATOR, ["--judgments", str(d_no_uuid), "--pass-name", "pass1", "--personas", str(p_jsonl), "--out", str(root / "out_a")])
            self.assertNotEqual(ra.returncode, 0, "Missing UUID must fail survey aggregation gate")
            agg_a = json.loads((root / "out_a" / "pass1_aggregate.json").read_text(encoding="utf-8"))
            self.assertGreater(agg_a["id_violation_count"], 0)

            # Case B: Missing persona response (3 of 4 rows) MUST FAIL by default
            d_missing = root / "missing_row"
            d_missing.mkdir()
            rows_b = [_valid_row(p) for p in personas[:3]]
            (d_missing / "pass1_b1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows_b) + "\n", encoding="utf-8")
            rb = run_py(AGGREGATOR, ["--judgments", str(d_missing), "--pass-name", "pass1", "--personas", str(p_jsonl), "--out", str(root / "out_b")])
            self.assertNotEqual(rb.returncode, 0, "Missing persona response must fail gate")
            agg_b = json.loads((root / "out_b" / "pass1_aggregate.json").read_text(encoding="utf-8"))
            self.assertEqual(agg_b["missing_count"], 1)
            self.assertEqual(agg_b["missing_idxs"], [3])

            # Case C: Duplicate idx MUST FAIL even if validity ratio would otherwise be high
            d_dup = root / "dup_idx"
            d_dup.mkdir()
            rows_c = [_valid_row(p) for p in personas] + [_valid_row(personas[0])]
            (d_dup / "pass1_b1.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in rows_c) + "\n", encoding="utf-8")
            rc = run_py(AGGREGATOR, ["--judgments", str(d_dup), "--pass-name", "pass1", "--personas", str(p_jsonl), "--out", str(root / "out_c")])
            self.assertNotEqual(rc.returncode, 0, "Duplicate idx must fail gate")
            agg_c = json.loads((root / "out_c" / "pass1_aggregate.json").read_text(encoding="utf-8"))
            self.assertGreater(agg_c["duplicate_count"], 0)

            # Case D: Audit Gate 1 directly catches missing UUID in raw judgments even without re-running aggregator,
            # and Gate 6 enforces Synthetic Intent vs Real Conversion separation
            study = root / "audit_check"
            run_py(HARNESS, ["init-study", "--study-dir", str(study), "--study-id", "aud-chk"])
            (study / "judgments" / "pass1_b1.jsonl").write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in rows_a) + "\n",
                encoding="utf-8",
            )
            r_aud_fail = run_py(HARNESS, ["audit", "--study-dir", str(study), "--personas", str(p_jsonl)])
            self.assertNotEqual(r_aud_fail.returncode, 0, "Audit G1 must directly catch missing UUID in raw judgments")

            # Fix judgments, verify intent_vs_real_conversion separation & ungrounded real purchase rate rejection
            clean_rows = [_valid_row(p) for p in personas]
            (study / "judgments" / "pass1_b1.jsonl").write_text(
                "\n".join(json.dumps(x, ensure_ascii=False) for x in clean_rows) + "\n",
                encoding="utf-8",
            )
            r_clean = run_py(AGGREGATOR, ["--judgments", str(study / "judgments"), "--pass-name", "pass1", "--personas", str(p_jsonl), "--out", str(study / "aggregate")])
            self.assertEqual(r_clean.returncode, 0)
            clean_agg = json.loads((study / "aggregate" / "pass1_aggregate.json").read_text(encoding="utf-8"))
            sep = clean_agg["intent_vs_real_conversion"]
            self.assertEqual(sep["observed_real_conversion"]["status"], "UNMEASURED")
            self.assertIsNone(sep["observed_real_conversion"]["actual_purchase_rate"])

            # Recording actual_purchase_rate_pct without sample_n in decision.json MUST FAIL Gate 6
            dec = json.loads((study / "decision.json").read_text(encoding="utf-8"))
            dec["conversion_separation_ledger"]["observed_real_conversion"]["actual_purchase_rate_pct"] = 12.5
            (study / "decision.json").write_text(json.dumps(dec, ensure_ascii=False), encoding="utf-8")
            r_g6_fail = run_py(HARNESS, ["audit", "--study-dir", str(study), "--personas", str(p_jsonl)])
            self.assertNotEqual(r_g6_fail.returncode, 0, "Recording real purchase rate without sample_n must fail G6")


if __name__ == "__main__":
    unittest.main()
