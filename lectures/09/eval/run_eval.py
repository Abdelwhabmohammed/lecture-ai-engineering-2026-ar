#!/usr/bin/env python3
"""Automated, rate-limit-aware evaluation runner for open-quri demo-api (/v1/chat).

Zero external dependencies (Python 3.10+ stdlib only).
Matches matsuolab/open-quri's exact ChatRequest contract:
  POST /v1/chat  {"message": "...", "request_token": "<uuid4>", "thread_id": null}
  (Optional: "scope": {"type": "course", "course_slug": "aie-2026"})

Features:
  - Fresh thread per question (thread_id=null -> zero history leakage)
  - Reads exact trace record appended to apps/demo-api/data/traces.jsonl
  - Incremental JSONL logging + --resume support
  - Retry with backoff on HTTP 429 / 503
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                pass
    return out


def fetch_request_schema(base_url: str, endpoint: str) -> dict[str, Any]:
    req = urllib.request.Request(f"{base_url.rstrip('/')}/openapi.json", headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            spec = json.loads(resp.read().decode("utf-8", errors="replace"))
    except Exception:
        return {}
    op = spec.get("paths", {}).get(endpoint, {}).get("post", {})
    schema = op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {})
    if "$ref" in schema:
        ref = schema["$ref"].split("/")[-1]
        schema = spec.get("components", {}).get("schemas", {}).get(ref, {})
    return schema


def post_sse_chat(url: str, payload: dict[str, Any], timeout: int = 240) -> tuple[int, str, str]:
    """Send POST to /v1/chat and consume SSE stream; returns (status, assembled_text, error_detail)."""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "Accept": "text/event-stream, application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            chunks: list[str] = []
            err_detail = ""
            raw = resp.read().decode("utf-8", errors="replace")
            for line in raw.splitlines():
                if not line.startswith("data:"):
                    continue
                body = line[5:].strip()
                if not body or body == "[DONE]":
                    continue
                try:
                    evt = json.loads(body)
                except json.JSONDecodeError:
                    continue
                if isinstance(evt, dict):
                    etype = evt.get("type", "")
                    if etype == "text-delta" and isinstance(evt.get("delta"), str):
                        chunks.append(evt["delta"])
                    elif etype == "error":
                        err_detail = str(evt.get("errorText") or evt.get("error") or evt)
                    elif isinstance(evt.get("delta"), str):
                        chunks.append(evt["delta"])
            return resp.status, "".join(chunks), err_detail
    except urllib.error.HTTPError as e:
        return e.code, "", e.read().decode("utf-8", errors="replace")[:800]
    except Exception as e:
        return 0, "", f"{type(e).__name__}: {e}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Lecture 09 Arabic eval suite against open-quri /v1/chat")
    ap.add_argument("--questions", type=Path, default=Path(__file__).with_name("questions.jsonl"))
    ap.add_argument("--base-url", default="http://127.0.0.1:8001")
    ap.add_argument("--endpoint", default="/v1/chat")
    ap.add_argument("--course-slug", default="", help="Optional course slug, e.g. aie-2026 (omit for all-course scope)")
    ap.add_argument("--traces", type=Path, required=True, help="Path to open-quri apps/demo-api/data/traces.jsonl")
    ap.add_argument("--out", type=Path, required=True, help="Output results JSONL for this run")
    ap.add_argument("--run-name", required=True, help="e.g. baseline, impl_fix, adv_topk3, adv_prompt_short, adv_model_flashlite")
    ap.add_argument("--delay", type=float, default=32.0, help="Seconds between questions (default 32s for free tier)")
    ap.add_argument("--max-retries", type=int, default=4, help="Retries on 429/503/SSE error")
    ap.add_argument("--only", default="", help="Comma-separated IDs, e.g. Q01,Q05")
    ap.add_argument("--resume", action="store_true", help="Skip IDs already completed with status=ok in --out")
    ap.add_argument("--inspect-only", action="store_true", help="Print /v1/chat request schema and exit")
    args = ap.parse_args()

    schema = fetch_request_schema(args.base_url, args.endpoint)
    if schema:
        print(f"POST {args.endpoint} props: {list(schema.get('properties', {}).keys())} | required: {schema.get('required', [])}")
    else:
        print(f"WARNING: Could not read OpenAPI schema from {args.base_url}/openapi.json")
    if args.inspect_only:
        print(json.dumps(schema, indent=2, ensure_ascii=False))
        return 0

    questions = read_jsonl(args.questions)
    if args.only:
        wanted = {x.strip() for x in args.only.split(",") if x.strip()}
        questions = [q for q in questions if q["id"] in wanted]

    done_ids: set[str] = set()
    if args.resume and args.out.exists():
        for row in read_jsonl(args.out):
            if row.get("status") == "ok":
                done_ids.add(row["id"])
        print(f"Resuming: skipping {len(done_ids)} completed question(s).")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    todo = [q for q in questions if q["id"] not in done_ids]
    print(f"Run '{args.run_name}': {len(todo)} question(s) (delay={args.delay}s)")

    url = f"{args.base_url.rstrip('/')}{args.endpoint}"
    for i, q in enumerate(todo, 1):
        qid = q["id"]
        text = q["question_ar"]
        payload: dict[str, Any] = {
            "message": text,
            "thread_id": None,
            "request_token": str(uuid.uuid4()),
        }
        if args.course_slug:
            payload["scope"] = {"type": "course", "course_slug": args.course_slug}

        before_len = len(read_jsonl(args.traces))
        print(f"[{i}/{len(todo)}] {qid} ({q['axis']}): {text[:70]}...")
        t0 = time.monotonic()
        status_code, streamed_text, err_detail = 0, "", ""
        trace: dict[str, Any] | None = None
        new_traces: list[dict[str, Any]] = []

        for attempt in range(args.max_retries + 1):
            status_code, streamed_text, err_detail = post_sse_chat(url, payload)
            after_traces = read_jsonl(args.traces)
            new_traces = after_traces[before_len:]
            trace = new_traces[-1] if new_traces else None

            if status_code == 200 and not err_detail and trace is not None:
                break
            is_retryable = (
                status_code in (429, 503)
                or "429" in err_detail
                or "503" in err_detail
                or "RESOURCE_EXHAUSTED" in err_detail
                or "rate" in err_detail.lower()
            )
            if is_retryable and attempt < args.max_retries:
                wait_s = 65 * (attempt + 1)
                print(f"  RETRYABLE ERROR (status={status_code}): {err_detail[:180]} | waiting {wait_s}s ({attempt+1}/{args.max_retries})...")
                time.sleep(wait_s)
                payload["request_token"] = str(uuid.uuid4())
                continue
            break

        wall_s = round(time.monotonic() - t0, 2)
        final_answer = (trace.get("answer") if trace and trace.get("answer") else streamed_text)
        ok = (status_code == 200 and not err_detail and trace is not None and bool(final_answer.strip()))

        rec = {
            "run": args.run_name,
            "id": qid,
            "axis": q["axis"],
            "lecture_scope": q.get("lecture_scope"),
            "question_ar": text,
            "status": "ok" if ok else f"err_{status_code}",
            "error": err_detail,
            "wall_s": wall_s,
            "answer": final_answer,
            "trace": trace,
            "new_trace_count": len(new_traces),
        }
        with args.out.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

        if trace:
            u = trace.get("usage") or {}
            v = trace.get("versions") or {}
            basis = trace.get("answer_basis") or {}
            tcs = trace.get("tool_calls") or []
            rej = len(basis.get("rejected") or [])
            cits = len(trace.get("citations") or [])
            print(
                f"  -> {'OK' if ok else 'WARN'} model={v.get('model')} "
                f"elapsed={trace.get('elapsed_s')}s in={u.get('input_tokens')} out={u.get('output_tokens')} "
                f"tools={len(tcs)} basis={basis.get('answer_type')} cits={cits} rej={rej} "
                f"prompt={str(v.get('prompt', v.get('prompt_hash', '')))[:10]}"
            )
            if ok:
                preview = final_answer.replace("\n", " ")[:140]
                print(f"     answer: {preview}...")
        else:
            print(f"  -> FAILED status={status_code} wall={wall_s}s err={err_detail[:220]}")

        if i < len(todo) and args.delay > 0:
            time.sleep(args.delay)

    print(f"Done. Saved results to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
