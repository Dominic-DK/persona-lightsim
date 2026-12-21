#!/usr/bin/env python3
"""Nemotron-Personas parquet → 국가별·조건별·할당(Quota) 표본 JSONL 샘플러 v2.

v1 대비 핵심 업그레이드 (MarketFitLab Decision-based Synthetic Research 반영):
- 기존 균등 무작위 추출(`--countries korea --n 1000 --seed 42`) 100% 하위 호환
- 조건부 스트리밍 필터 + 저수지 샘플링(100만 행 전체를 편향 없이 수 초 내 스캔)
- 할당(Quota) 층화 표본 추출(`--quota-spec quota.json`) — 이해관계자·세그먼트별 정밀 패널 구성
- `--full` 모드: 한국 26컬럼 전체(가족·여행·음식·스포츠·주거·군필·세부서술 포함) 무손실 보존 (IDI/FGI 필수)
- `uuid`, `idx`, `persona_name`, `quota_segment` 결정론 부여 + `sample_manifest.json` 감사 원장 출력

사용 예시:
  # 1) 기존 균등 무작위 추출 (하위 호환)
  uv run --with pyarrow python3 sample_personas.py --countries korea --n 100 --seed 42 --out ./personas

  # 2) 단일 조건 필터 + 26컬럼 무손실 추출 (IDI/FGI용)
  uv run --with pyarrow python3 sample_personas.py --countries korea --n 20 --seed 42 \
      --age-min 30 --age-max 55 --occupation "판매|상점" --full --out ./personas

  # 3) 할당(Quota) 층화 패널 추출 (다중 세그먼트 + 외부 커스텀 패널 병합 지원)
  uv run --with pyarrow python3 sample_personas.py --quota-spec quota.json --seed 42 --full --out ./personas

의존성: pyarrow (pandas 불필요).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import random
import re
import sys
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

try:
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    import pyarrow.parquet as pq
except ModuleNotFoundError:
    sys.exit(
        "This python has no pyarrow. Re-run with one of:\n"
        "  data/.venv-personas/bin/python " + " ".join(sys.argv) + "\n"
        "  uv run --with pyarrow python3 " + " ".join(sys.argv) + "\n"
        "  (or create the venv with: python3 scripts/setup_data.py --venv-only)"
    )

DEFAULT_BASE = os.environ.get("NEMOTRON_PERSONAS_BASE") or os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "..", "..", "data")
)

# 경량 모드(v1 호환 + uuid 보존)
COMPACT_WANT = [
    "uuid",
    "persona",
    "professional_persona",
    "arts_persona",
    "hobbies_and_interests_list",
    "skills_and_expertise_list",
    "career_goals_and_ambitions",
    "sex",
    "age",
    "marital_status",
    "education_level",
    "occupation",
    "province",
    "district",
    "country",
    "cultural_background",
    "family_type",
    "housing_type",
]

# 경량 모드 텍스트 트림 한도 (--full 지정 시 트림하지 않음)
TRIM_LIMITS = {
    "persona": 400,
    "professional_persona": 400,
    "arts_persona": 400,
    "career_goals_and_ambitions": 300,
    "cultural_background": 300,
}

# 한국어·영문 페르소나 텍스트에서 이름 추출 (없으면 uuid 앞 6자리 폴백)
_KO_NAME_RE = re.compile(r"^([가-힣]{2,4})\s*(?:씨|님)?(?:는|은|이|가|의)?(?:\s|,|$)")
_EN_NAME_RE = re.compile(r"^([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)")


def shards_for(country_dir: str) -> List[str]:
    """Select parquet shards per country (supports both flat and HuggingFace data/ subfolder layouts)."""
    name = os.path.basename(country_dir).lower()
    search_dirs = [country_dir]
    nested_data = os.path.join(country_dir, "data")
    if os.path.isdir(nested_data):
        search_dirs.append(nested_data)

    for sdir in search_dirs:
        if "belgium" in name:
            found = sorted(glob.glob(os.path.join(sdir, "[a-z][a-z]_BE.parquet")))
        elif "india" in name:
            found = sorted(glob.glob(os.path.join(sdir, "en_IN-*.parquet")))
        else:
            found = sorted(glob.glob(os.path.join(sdir, "train-*.parquet")))
        if found:
            return found

    # Fallback for custom NVIDIA Nemotron-Personas shard naming
    for sdir in search_dirs:
        found = sorted(glob.glob(os.path.join(sdir, "*.parquet")))
        if found:
            return found
    return []


def _extract_country_slug(dirname: str) -> Optional[str]:
    low = dirname.lower()
    prefix = "nemotron-personas-"
    if low.startswith(prefix) and len(low) > len(prefix):
        return low[len(prefix) :]
    return None


def find_country_dirs(base: str) -> List[Tuple[str, str]]:
    """Discover nemotron-personas-<country> directories case-insensitively under base."""
    if not os.path.isdir(base):
        return []
    found: Dict[str, str] = {}
    for entry in sorted(os.listdir(base)):
        full = os.path.join(base, entry)
        if not os.path.isdir(full):
            continue
        slug = _extract_country_slug(entry)
        if slug and slug not in found:
            found[slug] = full
    return sorted(found.items())


def resolve_country_dir(base: str, country: str) -> Optional[str]:
    target = country.strip().lower()
    for slug, path in find_country_dirs(base):
        if slug == target:
            return path
    # Direct subfolder fallback (e.g., <base>/korea)
    direct = os.path.join(base, target)
    if os.path.isdir(direct) and shards_for(direct):
        return direct
    return None


def extract_persona_name(row: Dict[str, Any], fallback_idx: int) -> str:
    if row.get("persona_name"):
        return str(row["persona_name"])
    text = str(row.get("persona") or "").strip()
    m = _KO_NAME_RE.match(text)
    if m:
        return m.group(1)
    m2 = _EN_NAME_RE.match(text)
    if m2:
        return m2.group(1)
    uid = str(row.get("uuid") or "")
    return f"P-{uid[:6]}" if uid else f"P-{fallback_idx:04d}"


def normalize_row(
    row: Dict[str, Any],
    idx: int,
    full: bool,
    quota_segment: Optional[str] = None,
    stakeholder_group: Optional[str] = None,
) -> Dict[str, Any]:
    out = dict(row)
    if not full:
        for col, lim in TRIM_LIMITS.items():
            val = out.get(col)
            if isinstance(val, str) and len(val) > lim:
                out[col] = val[:lim] + "…"
    out["idx"] = idx
    if not out.get("uuid"):
        out["uuid"] = f"synthetic-local-{idx:06d}"
    out["persona_name"] = extract_persona_name(out, idx)
    if quota_segment:
        out["quota_segment"] = quota_segment
    if stakeholder_group:
        out["stakeholder_group"] = stakeholder_group
    return out


def _build_arrow_filter(filters: Dict[str, Any], schema_names: List[str]):
    """pyarrow dataset pushdown 필터 구성."""
    flt = None

    def _and(a, b):
        return b if a is None else (a & b)

    if filters.get("sex") and "sex" in schema_names:
        vals = filters["sex"] if isinstance(filters["sex"], list) else [filters["sex"]]
        flt = _and(flt, pc.field("sex").isin(vals))
    if filters.get("age_min") is not None and "age" in schema_names:
        flt = _and(flt, pc.field("age") >= int(filters["age_min"]))
    if filters.get("age_max") is not None and "age" in schema_names:
        flt = _and(flt, pc.field("age") <= int(filters["age_max"]))
    if filters.get("province") and "province" in schema_names:
        vals = filters["province"] if isinstance(filters["province"], list) else [filters["province"]]
        flt = _and(flt, pc.field("province").isin(vals))
    if filters.get("district") and "district" in schema_names:
        vals = filters["district"] if isinstance(filters["district"], list) else [filters["district"]]
        flt = _and(flt, pc.field("district").isin(vals))
    if filters.get("education_level") and "education_level" in schema_names:
        vals = (
            filters["education_level"]
            if isinstance(filters["education_level"], list)
            else [filters["education_level"]]
        )
        flt = _and(flt, pc.field("education_level").isin(vals))
    if filters.get("marital_status") and "marital_status" in schema_names:
        vals = (
            filters["marital_status"]
            if isinstance(filters["marital_status"], list)
            else [filters["marital_status"]]
        )
        flt = _and(flt, pc.field("marital_status").isin(vals))
    if filters.get("family_type") and "family_type" in schema_names:
        vals = (
            filters["family_type"]
            if isinstance(filters["family_type"], list)
            else [filters["family_type"]]
        )
        flt = _and(flt, pc.field("family_type").isin(vals))
    if filters.get("housing_type") and "housing_type" in schema_names:
        vals = (
            filters["housing_type"]
            if isinstance(filters["housing_type"], list)
            else [filters["housing_type"]]
        )
        flt = _and(flt, pc.field("housing_type").isin(vals))
    if filters.get("occupation_regex") and "occupation" in schema_names:
        flt = _and(flt, pc.match_substring_regex(pc.field("occupation"), str(filters["occupation_regex"])))
    if filters.get("district_regex") and "district" in schema_names:
        flt = _and(flt, pc.match_substring_regex(pc.field("district"), str(filters["district_regex"])))
    return flt


def _matches_text_regex(row: Dict[str, Any], rx: Optional[re.Pattern]) -> bool:
    if rx is None:
        return True
    blob = " ".join(
        str(row.get(k) or "")
        for k in (
            "persona",
            "professional_persona",
            "family_persona",
            "arts_persona",
            "sports_persona",
            "travel_persona",
            "culinary_persona",
            "cultural_background",
            "hobbies_and_interests",
            "hobbies_and_interests_list",
            "skills_and_expertise",
            "skills_and_expertise_list",
            "career_goals_and_ambitions",
            "occupation",
        )
    )
    return bool(rx.search(blob))


def sample_uniform_fast(
    country_dir: str,
    n: int,
    rng: random.Random,
    full: bool,
) -> Tuple[Optional[List[Dict[str, Any]]], int]:
    """필터 없는 고속 균등 추출 (로우그룹 단위, 전체 스캔 불필요)."""
    shards = shards_for(country_dir)
    if not shards:
        return None, 0
    sizes = [pq.ParquetFile(s).metadata.num_rows for s in shards]
    total = sum(sizes)
    out_rows: List[Dict[str, Any]] = []
    for s, sz in zip(shards, sizes):
        take = max(1, round(n * sz / max(total, 1)))
        f = pq.ParquetFile(s)
        cols = list(f.schema_arrow.names) if full else [c for c in COMPACT_WANT if c in f.schema_arrow.names]
        ngroups = f.metadata.num_row_groups
        per_group: Dict[int, int] = {}
        for _ in range(take):
            g = rng.randrange(ngroups)
            per_group[g] = per_group.get(g, 0) + 1
        for g, k in per_group.items():
            tbl = f.read_row_group(g, columns=cols)
            idxs = rng.sample(range(tbl.num_rows), min(k, tbl.num_rows))
            for i in idxs:
                row = {c: tbl.column(c)[i].as_py() for c in cols}
                out_rows.append(row)
    rng.shuffle(out_rows)
    return out_rows[:n], total


def sample_filtered_reservoir(
    country_dir: str,
    n: int,
    filters: Dict[str, Any],
    rng: random.Random,
    full: bool,
    exclude_uuids: Optional[set] = None,
) -> Tuple[List[Dict[str, Any]], int, int]:
    """조건부 스트리밍 필터 + 편향 없는 저수지 샘플링 (100만 행 전수 스캔)."""
    shards = shards_for(country_dir)
    if not shards:
        return [], 0, 0

    dataset = ds.dataset(shards, format="parquet")
    schema_names = list(dataset.schema.names)
    total_rows = sum(pq.ParquetFile(s).metadata.num_rows for s in shards)

    cols = schema_names if full else [c for c in COMPACT_WANT if c in schema_names]
    text_rx = re.compile(str(filters["text_regex"]), re.IGNORECASE) if filters.get("text_regex") else None
    if text_rx is not None and not full:
        # text_regex 매칭에 필요한 컬럼이 스키마에 있으면 함께 읽음
        for extra in ("family_persona", "skills_and_expertise", "hobbies_and_interests"):
            if extra in schema_names and extra not in cols:
                cols.append(extra)

    flt = _build_arrow_filter(filters, schema_names)
    scanner = dataset.scanner(columns=cols, filter=flt, batch_size=16384)

    reservoir: List[Dict[str, Any]] = []
    matched = 0
    excluded = exclude_uuids or set()
    for batch in scanner.to_batches():
        for row in batch.to_pylist():
            uid = row.get("uuid")
            if uid and uid in excluded:
                continue
            if not _matches_text_regex(row, text_rx):
                continue
            matched += 1
            if len(reservoir) < n:
                reservoir.append(row)
            else:
                j = rng.randrange(matched)
                if j < n:
                    reservoir[j] = row
    rng.shuffle(reservoir)
    return reservoir, matched, total_rows


def sample_custom_jsonl(
    jsonl_path: str,
    n: int,
    filters: Dict[str, Any],
    rng: random.Random,
    exclude_uuids: Optional[set] = None,
) -> Tuple[List[Dict[str, Any]], int, int]:
    """도메인 특화 커스텀 패널 JSONL(예: handong 공무원 패널)에서도 동일하게 필터·추출."""
    text_rx = re.compile(str(filters["text_regex"]), re.IGNORECASE) if filters.get("text_regex") else None
    occ_rx = re.compile(str(filters["occupation_regex"]), re.IGNORECASE) if filters.get("occupation_regex") else None
    excluded = exclude_uuids or set()

    reservoir: List[Dict[str, Any]] = []
    total = 0
    matched = 0
    with open(jsonl_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            total += 1
            uid = row.get("uuid")
            if uid and uid in excluded:
                continue
            if filters.get("sex") and row.get("sex") not in (
                filters["sex"] if isinstance(filters["sex"], list) else [filters["sex"]]
            ):
                continue
            age = row.get("age")
            if filters.get("age_min") is not None and (age is None or int(age) < int(filters["age_min"])):
                continue
            if filters.get("age_max") is not None and (age is None or int(age) > int(filters["age_max"])):
                continue
            if occ_rx and not occ_rx.search(str(row.get("occupation") or "")):
                continue
            if not _matches_text_regex(row, text_rx):
                continue
            matched += 1
            if len(reservoir) < n:
                reservoir.append(row)
            else:
                j = rng.randrange(matched)
                if j < n:
                    reservoir[j] = row
    rng.shuffle(reservoir)
    return reservoir, matched, total


def demographic_summary(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    ages = [int(r["age"]) for r in rows if r.get("age") is not None]
    age_bands = Counter()
    for a in ages:
        if a < 35:
            age_bands["<35"] += 1
        elif a < 55:
            age_bands["35-54"] += 1
        else:
            age_bands["55+"] += 1
    return {
        "n": len(rows),
        "age_min": min(ages) if ages else None,
        "age_max": max(ages) if ages else None,
        "age_mean": round(sum(ages) / len(ages), 1) if ages else None,
        "age_bands": dict(age_bands),
        "sex": dict(Counter(str(r.get("sex") or "unknown") for r in rows)),
        "province_top5": Counter(str(r.get("province") or "unknown") for r in rows).most_common(5),
        "quota_segments": dict(Counter(str(r.get("quota_segment") or "unassigned") for r in rows)),
    }


def run_quota_mode(args: argparse.Namespace, base: str, rng: random.Random) -> None:
    spec = json.load(open(args.quota_spec, encoding="utf-8"))
    quotas = spec.get("quotas") or spec
    default_country = spec.get("country", "korea")
    study_name = spec.get("study_name", default_country)

    all_rows: List[Dict[str, Any]] = []
    seen_uuids: set = set()
    quota_reports: List[Dict[str, Any]] = []

    for q in quotas:
        seg_id = q.get("id") or q.get("name") or f"Q{len(quota_reports)+1}"
        seg_label = q.get("label") or seg_id
        stakeholder = q.get("stakeholder_group", "primary")
        target_n = int(q["n"])
        filters = q.get("filters") or {}

        if q.get("custom_jsonl"):
            rows, matched, total = sample_custom_jsonl(
                q["custom_jsonl"], target_n, filters, rng, exclude_uuids=seen_uuids
            )
            source_desc = q["custom_jsonl"]
        else:
            country = q.get("country", default_country)
            cdir = resolve_country_dir(base, country)
            if not cdir:
                raise SystemExit(
                    f"dataset directory not found for country '{country}' under {base} "
                    f"(expected nemotron-personas-{country} or Nemotron-Personas-{country.title()})"
                )
            rows, matched, total = sample_filtered_reservoir(
                cdir, target_n, filters, rng, full=args.full, exclude_uuids=seen_uuids
            )
            source_desc = os.path.basename(cdir)

        for r in rows:
            idx = len(all_rows)
            norm = normalize_row(
                r,
                idx=idx,
                full=args.full,
                quota_segment=seg_id,
                stakeholder_group=stakeholder,
            )
            norm["quota_label"] = seg_label
            if norm.get("uuid"):
                seen_uuids.add(norm["uuid"])
            all_rows.append(norm)

        shortfall = max(0, target_n - len(rows))
        quota_reports.append(
            {
                "id": seg_id,
                "label": seg_label,
                "stakeholder_group": stakeholder,
                "source": source_desc,
                "filters": filters,
                "requested_n": target_n,
                "sampled_n": len(rows),
                "matched_population": matched,
                "total_population": total,
                "match_rate_pct": round(matched / max(total, 1) * 100, 3),
                "shortfall": shortfall,
                "warning": (
                    f"할당 미달 ({len(rows)}/{target_n}) — 합성 풀 부족, 실제 조사 보강 필요"
                    if shortfall > 0
                    else None
                ),
            }
        )

    out_jsonl = os.path.join(args.out, f"{study_name}.jsonl")
    with open(out_jsonl, "w", encoding="utf-8") as fh:
        for r in all_rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")

    manifest = {
        "mode": "quota_stratified",
        "study_name": study_name,
        "seed": args.seed,
        "full_profile": bool(args.full),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "output_jsonl": os.path.abspath(out_jsonl),
        "total_sampled": len(all_rows),
        "quotas": quota_reports,
        "demographics": demographic_summary(all_rows),
    }
    manifest_path = os.path.join(args.out, "sample_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)

    print(
        f"quota sampling complete: study={study_name}, sampled={len(all_rows)}, "
        f"full={args.full} -> {out_jsonl}"
    )
    for qr in quota_reports:
        flag = " [SHORTFALL]" if qr["shortfall"] else ""
        print(
            f"  - {qr['id']} ({qr['label']}): {qr['sampled_n']}/{qr['requested_n']} "
            f"from {qr['matched_population']:,}/{qr['total_population']:,} ({qr['match_rate_pct']}%){flag}"
        )


def main() -> None:
    ap = argparse.ArgumentParser(description="Nemotron-Personas v2 균등·조건부·할당 샘플러")
    ap.add_argument("--base", default=DEFAULT_BASE, help="nemotron-personas-* 디렉토리들의 부모")
    ap.add_argument("--countries", default="", help="쉼표 구분 (예: korea,japan). 비우면 전체")
    ap.add_argument("--n", type=int, default=1000, help="국가당 표본 수")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", required=True, help="출력 디렉토리")
    ap.add_argument("--full", action="store_true", help="트림 없이 전체 컬럼(한국 26컬럼) 보존 (IDI/FGI 권장)")
    ap.add_argument("--quota-spec", default=None, help="할당(Quota) 층화 명세 JSON 경로")
    # 단일 조건 CLI 필터
    ap.add_argument("--sex", default=None)
    ap.add_argument("--age-min", type=int, default=None)
    ap.add_argument("--age-max", type=int, default=None)
    ap.add_argument("--province", default=None)
    ap.add_argument("--district", default=None)
    ap.add_argument("--education", dest="education_level", default=None)
    ap.add_argument("--marital", dest="marital_status", default=None)
    ap.add_argument("--family-type", dest="family_type", default=None)
    ap.add_argument("--housing-type", dest="housing_type", default=None)
    ap.add_argument("--occupation", dest="occupation_regex", default=None, help="직업 정규식 필터")
    ap.add_argument("--text-regex", default=None, help="전 서술 필드 정규식 필터")
    args = ap.parse_args()

    base = os.path.abspath(args.base)
    os.makedirs(args.out, exist_ok=True)
    rng = random.Random(args.seed)

    if args.quota_spec:
        run_quota_mode(args, base, rng)
        return

    cli_filters = {
        k: getattr(args, k)
        for k in (
            "sex",
            "age_min",
            "age_max",
            "province",
            "district",
            "education_level",
            "marital_status",
            "family_type",
            "housing_type",
            "occupation_regex",
            "text_regex",
        )
        if getattr(args, k) is not None
    }
    has_filters = bool(cli_filters)

    wanted = {c.strip().lower() for c in args.countries.split(",") if c.strip()}
    country_dirs = find_country_dirs(base)
    if not country_dirs:
        raise SystemExit(
            f"no nemotron-personas-* datasets found under {base}. "
            "Download NVIDIA Nemotron-Personas into data/nemotron-personas-<country>/ "
            "(or set NEMOTRON_PERSONAS_BASE), or run `python3 scripts/setup_data.py` for the 63MB lite pack."
        )

    manifest_countries: Dict[str, Any] = {}
    for cname, d in country_dirs:
        if wanted and cname not in wanted:
            continue

        if has_filters:
            raw_rows, matched, total = sample_filtered_reservoir(
                d, args.n, cli_filters, rng, full=args.full
            )
        else:
            raw_rows, total = sample_uniform_fast(d, args.n, rng, full=args.full)
            matched = total

        if raw_rows is None:
            print(f"{cname}: NO SHARDS — 스킵")
            continue

        norm_rows = [normalize_row(r, idx=i, full=args.full) for i, r in enumerate(raw_rows)]
        path = os.path.join(args.out, f"{cname}.jsonl")
        with open(path, "w", encoding="utf-8") as fh:
            for r in norm_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")

        manifest_countries[cname] = {
            "output_jsonl": os.path.abspath(path),
            "sampled_n": len(norm_rows),
            "matched_population": matched,
            "total_population": total,
            "demographics": demographic_summary(norm_rows),
        }
        print(
            f"{cname}: sampled={len(norm_rows)} (matched={matched:,}/{total:,}, full={args.full}) "
            f"-> {path} ({os.path.getsize(path) // 1024}KB)"
        )

    manifest_path = os.path.join(args.out, "sample_manifest.json")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(
            {
                "mode": "filtered" if has_filters else "uniform",
                "seed": args.seed,
                "full_profile": bool(args.full),
                "filters": cli_filters,
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "countries": manifest_countries,
            },
            fh,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    main()
