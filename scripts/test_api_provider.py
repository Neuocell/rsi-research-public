#!/usr/bin/env python3
"""Latency, stability, and compatibility benchmark for OpenAI-compatible LLM providers.

Tests:
1. /models listing (checks availability of RRSI target models)
2. Non-streaming chat/completions sequential probes (latency p50/p95/mean, usage token fields, JSON adherence)
3. Streaming chat/completions probes (TTFT & total latency)
4. 4-way concurrent burst probes (mirrors RRSI Harbor n=4 concurrency)

Never prints API keys. Outputs sanitized JSON summary to stdout or --out.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import statistics
import sys
import time
import urllib.error
import urllib.request
from typing import Any


def _normalize_base_url(url: str) -> str:
    url = url.strip().rstrip("/")
    if not url.endswith("/v1"):
        url = url + "/v1"
    return url


def _http_json(
    url: str,
    api_key: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 45.0,
) -> tuple[int, float, dict[str, Any] | None, str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "rrsi-provider-bench/1.0",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if data else "GET")
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            dt = time.perf_counter() - t0
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            return resp.status, dt, parsed, "" if parsed is not None else raw[:300]
    except urllib.error.HTTPError as e:
        dt = time.perf_counter() - t0
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        return e.code, dt, None, body
    except Exception as e:
        dt = time.perf_counter() - t0
        return 0, dt, None, f"{type(e).__name__}: {e}"


def _http_stream_ttft(
    url: str,
    api_key: str,
    payload: dict[str, Any],
    timeout: float = 45.0,
) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "rrsi-provider-bench/1.0",
    }
    p = dict(payload)
    p["stream"] = True
    data = json.dumps(p).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    t0 = time.perf_counter()
    ttft = None
    chunks = 0
    content_parts: list[str] = []
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            for raw_line in resp:
                line = raw_line.decode("utf-8", errors="replace").strip()
                if not line.startswith("data:"):
                    continue
                body = line[5:].strip()
                if body == "[DONE]":
                    break
                try:
                    ev = json.loads(body)
                except json.JSONDecodeError:
                    continue
                choices = ev.get("choices") or []
                if choices:
                    delta = choices[0].get("delta") or {}
                    txt = delta.get("content") or delta.get("reasoning_content") or ""
                    if txt:
                        if ttft is None:
                            ttft = time.perf_counter() - t0
                        chunks += 1
                        content_parts.append(txt)
            total = time.perf_counter() - t0
            return {
                "ok": status == 200 and chunks > 0,
                "status": status,
                "ttft_sec": round(ttft, 3) if ttft is not None else None,
                "total_sec": round(total, 3),
                "chunks": chunks,
                "sample": "".join(content_parts)[:120],
            }
    except urllib.error.HTTPError as e:
        total = time.perf_counter() - t0
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        return {"ok": False, "status": e.code, "ttft_sec": None, "total_sec": round(total, 3), "error": body}
    except Exception as e:
        total = time.perf_counter() - t0
        return {
            "ok": False,
            "status": 0,
            "ttft_sec": None,
            "total_sec": round(total, 3),
            "error": f"{type(e).__name__}: {e}",
        }


def _extract_reply_info(parsed: dict[str, Any] | None) -> tuple[bool, bool, dict[str, Any] | None, str]:
    if not isinstance(parsed, dict):
        return False, False, None, ""
    choices = parsed.get("choices") or []
    if not choices:
        return False, False, parsed.get("usage"), ""
    msg = choices[0].get("message") or {}
    content = msg.get("content") or ""
    usage = parsed.get("usage")
    json_ok = False
    try:
        obj = json.loads(content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip())
        json_ok = isinstance(obj, dict) and obj.get("status") == "ok"
    except Exception:
        json_ok = False
    return bool(content), json_ok, usage, content[:120]


def _percentile(vals: list[float], p: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 3)


def benchmark_provider(
    name: str,
    base_url: str,
    api_key: str,
    candidate_models: list[str],
    seq_runs: int = 5,
    concurrency: int = 4,
    timeout: float = 45.0,
) -> dict[str, Any]:
    norm_url = _normalize_base_url(base_url)
    report: dict[str, Any] = {
        "provider": name,
        "base_url": norm_url,
        "tested_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "models_endpoint": {},
        "model_probes": {},
    }

    # 1. /models
    status, dt, parsed, err = _http_json(f"{norm_url}/models", api_key, None, timeout=20.0)
    model_ids: list[str] = []
    if isinstance(parsed, dict) and isinstance(parsed.get("data"), list):
        model_ids = sorted({str(m.get("id")) for m in parsed["data"] if isinstance(m, dict) and m.get("id")})
    gpt_models = [m for m in model_ids if any(tok in m.lower() for tok in ("gpt", "codex", "o3", "o4", "deepseek", "claude"))]
    report["models_endpoint"] = {
        "status": status,
        "latency_sec": round(dt, 3),
        "total_models": len(model_ids),
        "interesting_models_sample": gpt_models[:60],
        "error": err if status != 200 else "",
    }

    # Pick models to test: check candidate_models in order, plus auto-pick first gpt model if none match
    to_test: list[str] = []
    for m in candidate_models:
        if m not in to_test:
            to_test.append(m)

    chat_url = f"{norm_url}/chat/completions"
    prompt_messages = [
        {"role": "system", "content": "Respond ONLY with valid compact JSON."},
        {"role": "user", "content": 'Return {"status": "ok", "sum": 42} and nothing else.'},
    ]

    for model in to_test:
        # First quick probe to see if model is supported
        payload: dict[str, Any] = {
            "model": model,
            "messages": prompt_messages,
            "temperature": 0,
            "max_tokens": 64,
        }
        # Some newer OpenAI reasoning models require max_completion_tokens instead of max_tokens; retry if 400 mentions it
        st, dt0, p0, e0 = _http_json(chat_url, api_key, payload, timeout=timeout)
        use_max_completion = False
        if st == 400 and "max_completion_tokens" in e0:
            payload.pop("max_tokens", None)
            payload["max_completion_tokens"] = 64
            payload.pop("temperature", None)
            use_max_completion = True
            st, dt0, p0, e0 = _http_json(chat_url, api_key, payload, timeout=timeout)

        has_txt, json_ok, usage0, sample0 = _extract_reply_info(p0)
        if st != 200:
            report["model_probes"][model] = {
                "supported": False,
                "first_status": st,
                "first_latency_sec": round(dt0, 3),
                "error": e0[:250],
            }
            continue

        # Sequential probes (including first one)
        seq_results = [
            {
                "status": st,
                "ok": st == 200 and has_txt,
                "json_ok": json_ok,
                "latency_sec": round(dt0, 3),
                "has_usage": isinstance(usage0, dict) and ("prompt_tokens" in usage0 or "input_tokens" in usage0),
                "usage": usage0,
                "sample": sample0,
            }
        ]
        for _ in range(max(0, seq_runs - 1)):
            s_i, d_i, p_i, e_i = _http_json(chat_url, api_key, payload, timeout=timeout)
            ht, jok, usg, smp = _extract_reply_info(p_i)
            seq_results.append(
                {
                    "status": s_i,
                    "ok": s_i == 200 and ht,
                    "json_ok": jok,
                    "latency_sec": round(d_i, 3),
                    "has_usage": isinstance(usg, dict) and ("prompt_tokens" in usg or "input_tokens" in usg),
                    "usage": usg,
                    "error": e_i[:200] if s_i != 200 else "",
                }
            )

        # Streaming probe (2 runs)
        stream_results = [_http_stream_ttft(chat_url, api_key, payload, timeout=timeout) for _ in range(2)]

        # Concurrent burst (4-way)
        def _one_concurrent(idx: int) -> dict[str, Any]:
            s_c, d_c, p_c, e_c = _http_json(chat_url, api_key, payload, timeout=timeout)
            ht, jok, usg, _ = _extract_reply_info(p_c)
            return {
                "worker": idx,
                "status": s_c,
                "ok": s_c == 200 and ht,
                "json_ok": jok,
                "latency_sec": round(d_c, 3),
                "error": e_c[:200] if s_c != 200 else "",
            }

        t_burst0 = time.perf_counter()
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as ex:
            conc_results = list(ex.map(_one_concurrent, range(concurrency)))
        burst_wall = round(time.perf_counter() - t_burst0, 3)

        seq_ok_lat = [r["latency_sec"] for r in seq_results if r["ok"]]
        conc_ok_lat = [r["latency_sec"] for r in conc_results if r["ok"]]
        ttfts = [r["ttft_sec"] for r in stream_results if r.get("ok") and r.get("ttft_sec") is not None]

        report["model_probes"][model] = {
            "supported": True,
            "used_max_completion_tokens": use_max_completion,
            "sequential": {
                "n": len(seq_results),
                "ok": sum(1 for r in seq_results if r["ok"]),
                "json_ok": sum(1 for r in seq_results if r["json_ok"]),
                "usage_reported": sum(1 for r in seq_results if r["has_usage"]),
                "mean_sec": round(statistics.mean(seq_ok_lat), 3) if seq_ok_lat else None,
                "p50_sec": _percentile(seq_ok_lat, 50),
                "p95_sec": _percentile(seq_ok_lat, 95),
                "max_sec": round(max(seq_ok_lat), 3) if seq_ok_lat else None,
                "details": seq_results,
            },
            "streaming": {
                "n": len(stream_results),
                "ok": sum(1 for r in stream_results if r.get("ok")),
                "mean_ttft_sec": round(statistics.mean(ttfts), 3) if ttfts else None,
                "details": stream_results,
            },
            "concurrent_burst": {
                "concurrency": concurrency,
                "wall_sec": burst_wall,
                "ok": sum(1 for r in conc_results if r["ok"]),
                "mean_sec": round(statistics.mean(conc_ok_lat), 3) if conc_ok_lat else None,
                "max_sec": round(max(conc_ok_lat), 3) if conc_ok_lat else None,
                "details": conc_results,
            },
        }

    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Benchmark OpenAI-compatible provider latency & stability")
    ap.add_argument("--name", required=True)
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--models", default="gpt-6-sol,gpt-6.2-sol,gpt-5.2,gpt-5,gpt-4o-mini")
    ap.add_argument("--seq-runs", type=int, default=5)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout", type=float, default=45.0)
    ap.add_argument("--out", default="")
    args = ap.parse_args()

    api_key = os.environ.get(args.api_key_env, "").strip()
    if not api_key:
        print(f"ERROR: env var {args.api_key_env} is empty", file=sys.stderr)
        return 2

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    res = benchmark_provider(
        name=args.name,
        base_url=args.base_url,
        api_key=api_key,
        candidate_models=models,
        seq_runs=args.seq_runs,
        concurrency=args.concurrency,
        timeout=args.timeout,
    )
    txt = json.dumps(res, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(txt + "\n")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
