#!/usr/bin/env python3
"""Aggregate Lecture 09 traces & compare baseline vs. single-change experiments.

Matches matsuolab/open-quri trace_log.py schema exactly:
  versions: {model, prompt / prompt_hash, index}
  tool_calls: [{name, args, results: [{block_id, title, retrieval_source, score, visible, excerpt}]}]
  answer_basis: {declared, answer_type, declared_ids, accepted_ids, rejected: [{id, reason}]}
  citations: [{block_id, title}]
  answer, answer_chars, elapsed_s, usage: {input_tokens, output_tokens}

Also computes research-paper-grounded diagnostics:
  - jq-equivalent sums: count, elapsed_s, input_tokens, output_tokens
  - Estimated API cost (for gemini-helium & gemini-3.5-flash-lite)
  - Mean, Median, P75 latency & tokens (Activation Context: tail/continuation cost)
  - Tool-call count, total chunks returned, duplicate-query ratio, invisible (visible=0) chunks hit
  - Label-free drift checks: rejected IDs by reason (invalid_uuid / not_returned / not_visible),
    missing basis declaration, sentence repetition ratio (Wait-CS & JQ/PAFT)
  - Paired Cohen's d for deltas (In-Context Neurofeedback: effect size, not just mean)
  - Per-axis breakdown (ARKV & Ark: task-heterogeneous sensitivity)
  - ○ / △ / × transition matrix (Lecture 9 slide 67: catch individual regressions ○→×)
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

# Published pricing per 1M tokens (input, output) from user's Gemini API docs screenshot
MODEL_PRICING: dict[str, tuple[float, float]] = {
    "gemini-4-carbon": (4.00, 20.00),
    "gemini-4-neon": (3.00, 15.00),
    "gemini-helium": (1.50, 7.50),
    "gemini-3.5-flash-lite": (0.30, 2.50),
}


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def percentile(vals: list[float], p: float) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    k = (len(s) - 1) * (p / 100.0)
    lo = math.floor(k)
    hi = math.ceil(k)
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (k - lo)


def sentence_repetition_ratio(text: str) -> float:
    if not text:
        return 0.0
    sents = [re.sub(r"\s+", " ", s.strip()) for s in re.split(r"[.!؟\n]+", text) if len(s.strip()) >= 15]
    if len(sents) <= 1:
        return 0.0
    return round(1.0 - len(set(sents)) / len(sents), 3)


def is_arabic_dominant(text: str) -> bool:
    ar = len(re.findall(r"[\u0600-\u06FF]", text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return ar >= lat and ar > 0


def estimate_cost(model: str, in_tok: int, out_tok: int) -> float | None:
    for key, (pin, pout) in MODEL_PRICING.items():
        if key in (model or ""):
            return (in_tok * pin + out_tok * pout) / 1_000_000.0
    return None


def extract_trace_fields(row: dict[str, Any]) -> dict[str, Any]:
    t = row.get("trace") if isinstance(row.get("trace"), dict) else row
    v = t.get("versions") or {}
    u = t.get("usage") or {}
    tool_calls = t.get("tool_calls") or []
    queries: list[str] = []
    n_chunks = 0
    n_invisible = 0
    for tc in tool_calls:
        if isinstance(tc, dict):
            q = (tc.get("args") or {}).get("query")
            if isinstance(q, str):
                queries.append(q.strip().lower())
            for r in tc.get("results") or []:
                n_chunks += 1
                if isinstance(r, dict) and r.get("visible") is False:
                    n_invisible += 1
    dup_q = len(queries) - len(set(queries))

    basis = t.get("answer_basis") or {}
    declared = bool(basis.get("declared", False))
    answer_type = basis.get("answer_type", "") if declared else "undeclared"
    rejected = basis.get("rejected") or []
    rej_reasons = Counter(r.get("reason", "unknown") for r in rejected if isinstance(r, dict))

    ans = t.get("answer") or row.get("answer") or ""
    cits = t.get("citations") or []
    model = v.get("model") or t.get("model") or ""
    prompt_sig = v.get("system_prompt_sha256") or v.get("prompt_hash") or v.get("prompt") or ""

    return {
        "id": row.get("id", t.get("question", "")[:20]),
        "axis": row.get("axis", "unknown"),
        "judgment": row.get("judgment", ""),
        "elapsed_s": float(t.get("elapsed_s") if t.get("elapsed_s") is not None else (row.get("wall_s") or 0.0)),
        "input_tokens": int(u.get("input_tokens") or 0),
        "output_tokens": int(u.get("output_tokens") or 0),
        "tool_calls": len(tool_calls),
        "n_chunks": n_chunks,
        "n_invisible": n_invisible,
        "dup_queries": dup_q,
        "basis_declared": declared,
        "answer_type": answer_type,
        "n_citations": len(cits),
        "n_rejected": len(rejected),
        "rej_reasons": rej_reasons,
        "answer_chars": int(t.get("answer_chars") or len(ans)),
        "rep_ratio": sentence_repetition_ratio(ans),
        "arabic_ok": is_arabic_dominant(ans) if ans else False,
        "model": model,
        "prompt": str(prompt_sig),
    }


def summarize_block(items: list[dict[str, Any]], label: str) -> None:
    if not items:
        print(f"=== {label}: 0 items ===")
        return
    el = [x["elapsed_s"] for x in items]
    it = [x["input_tokens"] for x in items]
    ot = [x["output_tokens"] for x in items]
    tc = [x["tool_calls"] for x in items]
    chk = [x["n_chunks"] for x in items]
    inv = sum(x["n_invisible"] for x in items)
    dups = sum(x["dup_queries"] for x in items)
    rej = sum(x["n_rejected"] for x in items)
    rej_all = Counter()
    for x in items:
        rej_all.update(x["rej_reasons"])
    undecl = sum(1 for x in items if not x["basis_declared"])
    ar_ok = sum(1 for x in items if x["arabic_ok"])
    atypes = Counter(x["answer_type"] for x in items)
    judg = Counter(x["judgment"] for x in items if x["judgment"])
    models = sorted({x["model"] for x in items if x["model"]})
    prompts = sorted({x["prompt"][:12] for x in items if x["prompt"]})
    tot_in, tot_out = sum(it), sum(ot)
    cost = estimate_cost(models[0], tot_in, tot_out) if len(models) == 1 else None

    print(f"\n=== {label} (n={len(items)}) ===")
    print(f"  model(s): {models} | prompt(s): {prompts}")
    if judg:
        print(f"  judgments: ○={judg.get('○',0)}  △={judg.get('△',0)}  ×={judg.get('×',0)}")
    cost_str = f" | est_cost=${cost:.5f}" if cost is not None else ""
    print(f"  TOTALS (jq-equiv): elapsed_s={sum(el):.1f} | input_tokens={tot_in:,} | output_tokens={tot_out:,} | total_tokens={tot_in+tot_out:,}{cost_str}")
    print(f"  elapsed_s:     mean={sum(el)/len(el):.2f}  med={percentile(el,50):.2f}  P75={percentile(el,75):.2f}")
    print(f"  input_tokens:  mean={tot_in/len(it):,.0f}  med={percentile([float(v) for v in it],50):,.0f}  P75={percentile([float(v) for v in it],75):,.0f}")
    print(f"  output_tokens: mean={tot_out/len(ot):,.0f}  med={percentile([float(v) for v in ot],50):,.0f}  P75={percentile([float(v) for v in ot],75):,.0f}")
    print(
        f"  retrieval:     tools/q={sum(tc)/len(tc):.2f}  chunks/q={sum(chk)/len(chk):.1f}  "
        f"dup_q={dups}  invisible_chunks_hit={inv}"
    )
    print(
        f"  drift checks:  arabic_ok={ar_ok}/{len(items)}  undeclared_basis={undecl}  "
        f"rejected_ids={rej} {dict(rej_all)}  answer_types={dict(atypes)}"
    )
    by_axis: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for x in items:
        by_axis[x["axis"]].append(x)
    if len(by_axis) > 1:
        print("  by axis:")
        for ax, grp in sorted(by_axis.items()):
            gj = Counter(x["judgment"] for x in grp if x["judgment"])
            jstr = f" ○={gj.get('○',0)} △={gj.get('△',0)} ×={gj.get('×',0)}" if gj else ""
            print(
                f"    {ax:18s} n={len(grp):2d} | el={sum(x['elapsed_s'] for x in grp)/len(grp):5.1f}s | "
                f"in={sum(x['input_tokens'] for x in grp)/len(grp):6,.0f} | "
                f"out={sum(x['output_tokens'] for x in grp)/len(grp):5,.0f} | "
                f"tc={sum(x['tool_calls'] for x in grp)/len(grp):.2f} | "
                f"rej={sum(x['n_rejected'] for x in grp)}{jstr}"
            )


def paired_cohens_d(diffs: list[float]) -> float:
    n = len(diffs)
    if n < 2:
        return 0.0
    m = sum(diffs) / n
    var = sum((x - m) ** 2 for x in diffs) / (n - 1)
    sd = math.sqrt(var)
    return 0.0 if sd == 0 else m / sd


def compare(before_items: list[dict[str, Any]], after_items: list[dict[str, Any]], b_label: str, a_label: str) -> None:
    bm = {x["id"]: x for x in before_items}
    am = {x["id"]: x for x in after_items}
    common = sorted(set(bm) & set(am))
    if not common:
        print(f"\nNo matching IDs between {b_label} and {a_label}.")
        return
    print(f"\n=== PAIRED COMPARISON: {b_label} -> {a_label} (n={len(common)}) ===")
    for key in ("elapsed_s", "input_tokens", "output_tokens", "tool_calls", "n_chunks", "n_rejected"):
        diffs = [am[i][key] - bm[i][key] for i in common]
        bsum = sum(bm[i][key] for i in common)
        asum = sum(am[i][key] for i in common)
        pct = ((asum - bsum) / bsum * 100.0) if bsum else 0.0
        d = paired_cohens_d(diffs)
        print(f"  {key:14s}: {bsum:,.1f} -> {asum:,.1f}  (delta={asum-bsum:+,.1f}, {pct:+.1f}%, paired_d={d:+.2f})")

    bcost = sum(estimate_cost(bm[i]["model"], bm[i]["input_tokens"], bm[i]["output_tokens"]) or 0.0 for i in common)
    acost = sum(estimate_cost(am[i]["model"], am[i]["input_tokens"], am[i]["output_tokens"]) or 0.0 for i in common)
    if bcost > 0 or acost > 0:
        cpct = ((acost - bcost) / bcost * 100.0) if bcost else 0.0
        print(f"  {'est_cost_usd':14s}: ${bcost:.5f} -> ${acost:.5f}  ({cpct:+.1f}%)")

    trans = Counter((bm[i]["judgment"], am[i]["judgment"]) for i in common if bm[i]["judgment"] and am[i]["judgment"])
    if trans:
        print("  judgment transitions (before -> after):")
        for (jb, ja), cnt in sorted(trans.items()):
            tag = " [REGRESSION]" if (jb == "○" and ja in ("△", "×")) or (jb == "△" and ja == "×") else ""
            print(f"    {jb} -> {ja}: {cnt}{tag}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--judgments", type=Path, default=None)
    args = ap.parse_args()

    jmap: dict[tuple[str, str], str] = {}
    if args.judgments and args.judgments.exists():
        for j in read_jsonl(args.judgments):
            jmap[(j.get("run", ""), j.get("id", ""))] = j.get("judgment", "")

    loaded: list[tuple[str, list[dict[str, Any]]]] = []
    for p in args.files:
        rows = read_jsonl(p)
        items = []
        for r in rows:
            it = extract_trace_fields(r)
            run_key = r.get("run", p.stem)
            if (run_key, it["id"]) in jmap:
                it["judgment"] = jmap[(run_key, it["id"])]
            items.append(it)
        summarize_block(items, p.stem)
        loaded.append((p.stem, items))

    if len(loaded) >= 2:
        b_label, b_items = loaded[0]
        for a_label, a_items in loaded[1:]:
            compare(b_items, a_items, b_label, a_label)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
