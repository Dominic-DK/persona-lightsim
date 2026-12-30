#!/usr/bin/env python3
"""증류된 페르소나 카드 + 결정/가설/IDI/FGI/팩트체크 → 로컬 오픈크랩 팩(sqlite + nodes.json) 적재/질의 v2.

v1과 100% 하위 호환되면서 Decision-based Synthetic Research 산출물 전체를 단일 지식 팩으로 통합한다.
- 불변(PersonaCard / Evidence)과 가변(Judgment / InterviewTranscript / FocusGroupSession / Hypothesis)을 분리 적재.
- 기존 질의 3종(`payment_segments`, `top_objections`, `card_evidence`) 유지.
- 신규 질의 5종(`hypothesis_signals`, `idi_codes`, `fgi_shifts`, `fact_checks`, `study_overview`) 추가.

적재:
  python3 build_opencrab_pack.py build --cards cards.json --brief brief.md \
      --brief-id myproduct --pack persona_pack.sqlite3 [--study-dir <study dir>]
질의:
  python3 build_opencrab_pack.py query --pack persona_pack.sqlite3 --q payment_segments
  python3 build_opencrab_pack.py query --pack persona_pack.sqlite3 --q idi_codes
  python3 build_opencrab_pack.py query --pack persona_pack.sqlite3 --q fgi_shifts
  python3 build_opencrab_pack.py query --pack persona_pack.sqlite3 --q hypothesis_signals
  python3 build_opencrab_pack.py query --pack persona_pack.sqlite3 --q fact_checks
표준 라이브러리만 사용.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    space TEXT NOT NULL,
    node_type TEXT NOT NULL,
    node_id TEXT NOT NULL UNIQUE,
    properties_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    relation TEXT NOT NULL,
    from_node TEXT NOT NULL,
    to_node TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE(relation, from_node, to_node)
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def upsert_node(cur, space, node_type, node_id, props) -> None:
    cur.execute(
        "INSERT INTO nodes(space, node_type, node_id, properties_json, created_at) "
        "VALUES(?,?,?,?,?) ON CONFLICT(node_id) DO UPDATE SET "
        "properties_json=excluded.properties_json",
        (space, node_type, node_id, json.dumps(props, ensure_ascii=False), now()),
    )


def add_edge(cur, relation, from_node, to_node) -> None:
    cur.execute(
        "INSERT OR IGNORE INTO edges(relation, from_node, to_node, created_at) "
        "VALUES(?,?,?,?)",
        (relation, from_node, to_node, now()),
    )


def slug(s: str) -> str:
    return "".join(c if c.isalnum() else "-" for c in str(s).lower()).strip("-")[:48]


def _ingest_study_dir(cur, study_dir: str, brief_id: str, brief_node: str) -> dict:
    counts = {"hypotheses": 0, "idi": 0, "codes": 0, "fgi": 0, "fact_checks": 0}
    if not study_dir or not os.path.isdir(study_dir):
        return counts

    # Decision
    dec_path = os.path.join(study_dir, "decision.json")
    dec_node = f"pp:decision:{brief_id}"
    if os.path.exists(dec_path):
        dec = json.load(open(dec_path, encoding="utf-8"))
        upsert_node(cur, "concept", "Decision", dec_node, dec)
        add_edge(cur, "framed_for", dec_node, brief_node)

    # Hypotheses + signals from aggregate
    agg_path = os.path.join(study_dir, "aggregate", "pass2_aggregate.json")
    if not os.path.exists(agg_path):
        agg_path = os.path.join(study_dir, "aggregate", "pass1_aggregate.json")
    sig_map = {}
    if os.path.exists(agg_path):
        agg = json.load(open(agg_path, encoding="utf-8"))
        for hs in agg.get("hypothesis_signals") or []:
            sig_map[hs.get("id")] = hs

    hyp_path = os.path.join(study_dir, "hypotheses.json")
    if os.path.exists(hyp_path):
        hdoc = json.load(open(hyp_path, encoding="utf-8"))
        for h in hdoc.get("hypotheses") or []:
            hid = h.get("id", f"H{counts['hypotheses']+1}")
            h_node = f"pp:hypothesis:{brief_id}:{slug(hid)}"
            props = dict(h)
            if hid in sig_map:
                props["signal_eval"] = sig_map[hid]
            upsert_node(cur, "concept", "Hypothesis", h_node, props)
            add_edge(cur, "tests", h_node, dec_node)
            counts["hypotheses"] += 1

    # IDI transcripts + qualitative codes
    idi_dir = os.path.join(study_dir, "idi", "transcripts")
    if os.path.isdir(idi_dir):
        for fn in sorted(os.listdir(idi_dir)):
            if not fn.endswith(".json"):
                continue
            d = json.load(open(os.path.join(idi_dir, fn), encoding="utf-8"))
            iid = d.get("interview_id") or os.path.splitext(fn)[0]
            i_node = f"pp:idi:{brief_id}:{slug(iid)}"
            upsert_node(
                cur,
                "resource",
                "InterviewTranscript",
                i_node,
                {
                    "interview_id": iid,
                    "persona_idx": d.get("persona_idx"),
                    "persona_uuid": d.get("persona_uuid"),
                    "persona_name": d.get("persona_name"),
                    "quota_segment": d.get("quota_segment"),
                    "stakeholder_group": d.get("stakeholder_group"),
                    "one_liner": d.get("one_liner"),
                    "stance_summary": d.get("stance_summary"),
                    "turn_count": len(d.get("turns") or []),
                    "epistemic_label": "합성 응답 · 검증 전 가설",
                },
            )
            add_edge(cur, "interviewed_for", i_node, brief_node)
            counts["idi"] += 1
            for t in d.get("turns") or []:
                for ci, c in enumerate(t.get("codes") or []):
                    c_node = f"pp:qcode:{brief_id}:{slug(iid)}:t{t.get('turn',0)}:{ci}"
                    upsert_node(
                        cur,
                        "concept",
                        "QualitativeCode",
                        c_node,
                        {
                            "interview_id": iid,
                            "persona_name": d.get("persona_name"),
                            "persona_uuid": d.get("persona_uuid"),
                            "type": c.get("type", "code"),
                            "label": c.get("label", ""),
                            "quote": c.get("quote", ""),
                        },
                    )
                    add_edge(cur, "coded_from", c_node, i_node)
                    counts["codes"] += 1

    # FGI sessions + stance shifts
    fgi_dir = os.path.join(study_dir, "fgi", "transcripts")
    if os.path.isdir(fgi_dir):
        for fn in sorted(os.listdir(fgi_dir)):
            if not fn.endswith(".json"):
                continue
            f = json.load(open(os.path.join(fgi_dir, fn), encoding="utf-8"))
            sid = f.get("session_id") or os.path.splitext(fn)[0]
            f_node = f"pp:fgi:{brief_id}:{slug(sid)}"
            upsert_node(
                cur,
                "resource",
                "FocusGroupSession",
                f_node,
                {
                    "session_id": sid,
                    "panel_size": len(f.get("pre_stances") or []),
                    "round_count": len(f.get("rounds") or []),
                    "pre_stances": f.get("pre_stances") or [],
                    "post_stances": f.get("post_stances") or [],
                    "emergent_fault_lines": f.get("emergent_fault_lines") or [],
                    "consensus_conditions": f.get("consensus_conditions") or [],
                    "epistemic_label": "합성 응답 · 검증 전 가설",
                },
            )
            add_edge(cur, "discussed_for", f_node, brief_node)
            counts["fgi"] += 1

    # Fact checks
    fc_path = os.path.join(study_dir, "fact_check.json")
    if os.path.exists(fc_path):
        fc = json.load(open(fc_path, encoding="utf-8"))
        for i, item in enumerate(fc.get("items") or []):
            fc_node = f"pp:factcheck:{brief_id}:{i}"
            upsert_node(cur, "resource", "FactCheck", fc_node, item)
            add_edge(cur, "fact_checks", fc_node, brief_node)
            counts["fact_checks"] += 1

    return counts


def build(args: argparse.Namespace) -> None:
    conn = sqlite3.connect(args.pack)
    cur = conn.cursor()
    cur.executescript(SCHEMA)

    brief_node = f"pp:brief:{args.brief_id}"
    upsert_node(
        cur,
        "resource",
        "ProductBrief",
        brief_node,
        {
            "name": args.brief_id,
            "source_path": os.path.abspath(args.brief) if args.brief else "",
            "loaded_at": now(),
        },
    )

    n_cards = n_evi = 0
    if args.cards and os.path.exists(args.cards):
        cards_doc = json.load(open(args.cards, encoding="utf-8"))
        cards = cards_doc["cards"] if isinstance(cards_doc, dict) else cards_doc

        for card in cards:
            card_id = card.get("card_id") or slug(card["segment"])
            card_node = f"pp:card:{card_id}"
            seg_node = f"pp:segment:{slug(card['segment'])}"

            upsert_node(
                cur,
                "concept",
                "Segment",
                seg_node,
                {
                    "label": card["segment"],
                    "country": card.get("country", ""),
                    "size_pct": card.get("size_pct"),
                },
            )
            upsert_node(
                cur,
                "concept",
                "PersonaCard",
                card_node,
                {
                    "label": card["immutable"].get("label", card_id),
                    "country": card.get("country", ""),
                    "demographics": card["immutable"].get("demographics", ""),
                    "narrative": card["immutable"].get("narrative", ""),
                },
            )
            add_edge(cur, "represents", card_node, seg_node)
            n_cards += 1

            for i, ev in enumerate(card.get("evidence", [])):
                ev_node = f"pp:evidence:{card_id}:{i}"
                upsert_node(
                    cur,
                    "resource",
                    "Evidence",
                    ev_node,
                    {
                        "quote": ev.get("quote", ""),
                        "persona_idx": ev.get("persona_idx"),
                        "persona_uuid": ev.get("persona_uuid"),
                        "field": ev.get("field", ""),
                    },
                )
                add_edge(cur, "supported_by", card_node, ev_node)
                n_evi += 1

            j = card.get("judgment", {})
            j_node = f"pp:judgment:{args.brief_id}:{card_id}"
            upsert_node(
                cur,
                "concept",
                "Judgment",
                j_node,
                {
                    "adoption": j.get("adoption"),
                    "payment": j.get("payment"),
                    "key_reason": j.get("key_reason", ""),
                    "key_objection": j.get("key_objection", ""),
                    "opinion_shift": j.get("opinion_shift", "none"),
                },
            )
            add_edge(cur, "judged_for", j_node, brief_node)
            add_edge(cur, "judged_by", j_node, card_node)

    study_counts = _ingest_study_dir(cur, args.study_dir, args.brief_id, brief_node)
    conn.commit()

    export = {}
    for space, node_type, node_id, props, created in cur.execute(
        "SELECT space, node_type, node_id, properties_json, created_at FROM nodes"
    ):
        export[f"{space}::{node_id}"] = {
            "space": space,
            "node_type": node_type,
            "node_id": node_id,
            "properties": json.loads(props),
            "updated_at": created,
        }
    export_path = os.path.splitext(args.pack)[0] + "_nodes.json"
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(export, f, ensure_ascii=False, indent=2)

    print(
        f"pack built: cards={n_cards}, evidence={n_evi}, "
        f"hypotheses={study_counts['hypotheses']}, idi={study_counts['idi']}, "
        f"codes={study_counts['codes']}, fgi={study_counts['fgi']}, "
        f"fact_checks={study_counts['fact_checks']}, nodes={len(export)}, "
        f"db={args.pack}, export={export_path}"
    )
    conn.close()


def query(args: argparse.Namespace) -> int:
    conn = sqlite3.connect(args.pack)
    cur = conn.cursor()

    def props(node_id):
        row = cur.execute("SELECT properties_json FROM nodes WHERE node_id=?", (node_id,)).fetchone()
        return json.loads(row[0]) if row else {}

    if args.q == "payment_segments":
        rows = cur.execute(
            """
            SELECT j.node_id, j.properties_json, e2.to_node
            FROM nodes j
            JOIN edges e2 ON e2.from_node = j.node_id AND e2.relation = 'judged_by'
            WHERE j.node_type = 'Judgment'
            """
        ).fetchall()
        out = []
        for _, j_props, card_id in rows:
            jp = json.loads(j_props)
            pay_val = str(jp.get("payment") or "")
            if any(tok in pay_val for tok in ("lifetime", "monthly", "yearly", "subscription", "paid", "micro_credit")):
                cp = props(card_id)
                seg = cur.execute(
                    "SELECT to_node FROM edges WHERE from_node=? AND relation='represents'",
                    (card_id,),
                ).fetchone()
                out.append(
                    {
                        "segment": props(seg[0]).get("label") if seg else None,
                        "card": cp.get("label"),
                        "payment": pay_val,
                        "synthetic_payment_intent": pay_val,
                        "observed_real_purchase_rate": None,
                        "근거": jp.get("key_reason"),
                    }
                )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    if args.q == "top_objections":
        rows = cur.execute("SELECT properties_json FROM nodes WHERE node_type='Judgment'").fetchall()
        objections = [json.loads(r[0]).get("key_objection") for r in rows]
        objections = [o for o in objections if o]
        print(json.dumps(objections, ensure_ascii=False, indent=2))
        return len(objections)

    if args.q == "card_evidence":
        card_node = f"pp:card:{args.card}"
        evs = cur.execute(
            "SELECT to_node FROM edges WHERE from_node=? AND relation='supported_by'",
            (card_node,),
        ).fetchall()
        out = {"card": props(card_node), "evidence": [props(e[0]) for e in evs]}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(evs)

    if args.q == "hypothesis_signals":
        rows = cur.execute("SELECT properties_json FROM nodes WHERE node_type='Hypothesis'").fetchall()
        out = [json.loads(r[0]) for r in rows]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    if args.q == "idi_codes":
        rows = cur.execute("SELECT properties_json FROM nodes WHERE node_type='QualitativeCode'").fetchall()
        out = [json.loads(r[0]) for r in rows]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    if args.q == "fgi_shifts":
        rows = cur.execute("SELECT properties_json FROM nodes WHERE node_type='FocusGroupSession'").fetchall()
        out = []
        for r in rows:
            s = json.loads(r[0])
            out.append(
                {
                    "session_id": s.get("session_id"),
                    "emergent_fault_lines": s.get("emergent_fault_lines"),
                    "consensus_conditions": s.get("consensus_conditions"),
                    "post_stances": s.get("post_stances"),
                }
            )
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    if args.q == "fact_checks":
        rows = cur.execute("SELECT properties_json FROM nodes WHERE node_type='FactCheck'").fetchall()
        out = [json.loads(r[0]) for r in rows]
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    if args.q == "study_overview":
        rows = cur.execute(
            "SELECT node_type, COUNT(*) FROM nodes GROUP BY node_type ORDER BY node_type"
        ).fetchall()
        out = {nt: cnt for nt, cnt in rows}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return len(out)

    raise SystemExit(f"unknown query: {args.q}")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--cards", default=None)
    b.add_argument("--brief", default=None)
    b.add_argument("--brief-id", required=True)
    b.add_argument("--pack", required=True)
    b.add_argument("--study-dir", default=None, help="decision/hypotheses/idi/fgi/fact_check가 있는 스터디 디렉토리")
    q = sub.add_parser("query")
    q.add_argument("--pack", required=True)
    q.add_argument("--q", required=True)
    q.add_argument("--card", default=None)
    args = ap.parse_args()
    if args.cmd == "build":
        build(args)
    else:
        query(args)
        raise SystemExit(0)


if __name__ == "__main__":
    main()
