#!/usr/bin/env python3
"""Stage 0 resilient runner on 105:
  0A: TB2.1 8-task heavy canary at n=8 on provider_a
  0B: TB4.1 2-task image-pull + grading smoke on provider_a
  0C-1: TB2.1 heldout_base 2-task repair under 699dd65 (bn-fit-modify, winning-avg-corewars)
  0C-2: TB4.1 Core-30 clean Base anchor (25ef34c, evaluator 699dd65)

Zero modifications to <REMOTE_WORKSPACE>/rrsi source files (clean 699dd65).
Reads provider credentials from ~/.config/rrsi/providers.env via use_provider.sh provider_a.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path("<REMOTE_WORKSPACE>/rrsi")
OUT_ROOT = REPO / "runs_stage0_v3"
JOBS_DIR = OUT_ROOT / "jobs"
STATUS_PATH = OUT_ROOT / "stage0_status.json"
RUN_EVAL = REPO / "domains/coding/scripts/run_eval.sh"

sys.path.insert(0, str(REPO))
from domains.coding.adapter import infra_failure, _load_result, _reward, _tokens  # noqa: E402

CANARY_8 = [
    "caffe-cifar-10",
    "adaptive-rejection-sampler",
    "build-pmars",
    "build-cython-ext",
    "build-pov-ray",
    "cobol-modernization",
    "extract-elf",
    "regex-log",
]
TB41_SMOKE_2 = ["react-lead-form", "vf2-speedup-networkx"]
TB21_REPAIR_2 = ["bn-fit-modify", "winning-avg-corewars"]
TB41_CORE_30 = [
    "atrx-vep-crispr",
    "bun-sourcemap-leak",
    "cad-model",
    "cargo-flight-dispatch",
    "ctr-optimization",
    "embedding-drift-monitor",
    "foodstuff-beta-activity",
    "freecad-impeller",
    "freecad-platform-drawing",
    "freight-dispatch-shift",
    "glycan-ms2-elucidation",
    "gsea-proteomics",
    "heat-pump-warranty",
    "ks-solver-cpp",
    "kv-live-surgery",
    "layout-config-recreation",
    "mp-checkpoint-consolidation",
    "music-harmony",
    "mvcc-lsm-compaction",
    "payments-pipeline-fix",
    "photonic-waveguide-routing",
    "pretrain-shard-corruption",
    "production-planning",
    "react-lead-form",
    "risk-scorer-replay",
    "roy-polymorph-cn",
    "session-window-debug",
    "shadow-relay",
    "sound-change-cascade",
    "vf2-speedup-networkx"
]


def var_free_gib() -> float:
    st = shutil.disk_usage("/var")
    return round(st.free / (1024 ** 3), 2)


def active_bridge_networks() -> int:
    try:
        p = subprocess.run(
            ["docker", "network", "ls", "--filter", "driver=bridge", "-q"],
            capture_output=True, text=True, timeout=10,
        )
        return len([l for l in p.stdout.splitlines() if l.strip()])
    except Exception:
        return 0


def adaptive_concurrency(target: int) -> int:
    subprocess.run(["docker", "network", "prune", "-f"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    nets = active_bridge_networks()
    cap = max(2, 28 - nets)
    eff = min(target, cap)
    print(f"[stage0] active_bridge_networks={nets} -> target={target}, effective_n={eff}, var_free={var_free_gib()} GiB", flush=True)
    return eff


def run_harbor_job(job_name: str, dataset: str, tasks: list[str], n_concurrent: int, k: int = 1) -> tuple[int, float]:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    cmd = [str(RUN_EVAL), job_name, dataset, str(k), str(n_concurrent), "--jobs-dir", str(JOBS_DIR)]
    for t in tasks:
        cmd += ["-i", f"terminal-bench/{t}"]
    env = os.environ.copy()
    env["MODEL"] = "openai/gpt-6-sol"
    env["RRSI_GUARD_MIN_FREE_GB"] = "10"
    env["RRSI_GUARD_ALLOW_RECLAIM"] = "0"
    t0 = time.time()
    print(f"[stage0] LAUNCH {job_name} ({len(tasks)} tasks, dataset={dataset}, n={n_concurrent}, k={k})", flush=True)
    proc = subprocess.run(cmd, env=env)
    dt = round(time.time() - t0, 1)
    print(f"[stage0] DONE   {job_name} rc={proc.returncode} wall={dt}s var_free={var_free_gib()} GiB", flush=True)
    return proc.returncode, dt


def grade_job(job_name: str, tasks: list[str]) -> dict:
    jdir = JOBS_DIR / job_name
    by_task: dict[str, list[Path]] = {t: [] for t in tasks}
    if jdir.exists():
        for rj in sorted(jdir.glob("*/result.json")):
            td = rj.parent
            res = _load_result(td) or {}
            raw_t = str(res.get("task_name") or td.name.split("__")[0])
            tname = raw_t.split("/")[-1]
            if tname in by_task:
                by_task[tname].append(td)

    per_task = {}
    passes = 0
    missing_tasks = []
    infra_errors = []
    tok_vals = []
    for t in tasks:
        valid = None
        last_exc = None
        for td in by_task[t]:
            res = _load_result(td) or {}
            exc = res.get("exception_info") or {}
            exc_type = exc.get("exception_type") if isinstance(exc, dict) else (str(exc)[:60] if exc else None)
            exc_msg = (exc.get("exception_message") or "")[:180] if isinstance(exc, dict) else ""
            if infra_failure(res, td):
                infra_errors.append({"task": t, "type": exc_type, "msg": exc_msg})
                last_exc = (exc_type, exc_msg)
                continue
            rw = _reward(res)
            tok = _tokens(res)
            valid = {
                "reward": rw if rw is not None else 0.0,
                "tokens": tok,
                "exc_type": exc_type,
                "exc_msg": exc_msg,
                "trial_dir": td.name,
            }
            break
        if valid is None:
            missing_tasks.append(t)
            per_task[t] = {"reward": None, "tokens": None, "missing": True, "last_infra_exc": last_exc}
        else:
            if valid["reward"] == 1.0:
                passes += 1
            if valid["tokens"] is not None and valid["tokens"] > 0:
                tok_vals.append(valid["tokens"])
            per_task[t] = dict(valid, missing=False)

    n = len(tasks)
    return {
        "job_name": job_name,
        "n_tasks": n,
        "passes": passes,
        "S": round(passes / max(1, n), 6),
        "missing": len(missing_tasks),
        "missing_tasks": missing_tasks,
        "mean_C": round(sum(tok_vals) / len(tok_vals), 2) if tok_vals else None,
        "token_n": len(tok_vals),
        "infra_errors": infra_errors,
        "per_task": per_task,
    }


def merge_repair_into(base_job: str, repair_job: str, tasks: list[str]) -> None:
    bdir = JOBS_DIR / base_job
    rdir = JOBS_DIR / repair_job
    if not rdir.exists():
        return
    for rj in sorted(rdir.glob("*/result.json")):
        td = rj.parent
        res = _load_result(td) or {}
        if infra_failure(res, td):
            continue
        dst = bdir / td.name
        if not dst.exists():
            shutil.copytree(td, dst)


def save_status(status: dict) -> None:
    status["updated_at_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    status["var_free_gib"] = var_free_gib()
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    tmp = STATUS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(STATUS_PATH)


def main() -> int:
    status = {
        "started_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "evaluator_commit": "699dd65",
        "harness_base_commit": "25ef34c",
        "model": "openai/gpt-6-sol",
        "provider": os.environ.get("OPENAI_BASE_URL", ""),
        "var_free_start_gib": var_free_gib(),
        "stages": {},
    }
    save_status(status)

    # --- Stage 0A: 8-task heavy canary at n=8 ---
    status["current_stage"] = "0A_canary_n8"
    save_status(status)
    eff_n = adaptive_concurrency(8)
    rc_a, dt_a = run_harbor_job("canary_n8", "terminal-bench/terminal-bench-2-1", CANARY_8, eff_n, k=1)
    g_a = grade_job("canary_n8", CANARY_8)
    g_a.update(rc=rc_a, wall_s=dt_a, effective_n=eff_n, var_free_after_gib=var_free_gib())
    status["stages"]["0A_canary_n8"] = g_a
    save_status(status)

    # --- Stage 0B: TB4.1 2-task image pull + grading smoke ---
    status["current_stage"] = "0B_tb41_smoke2"
    save_status(status)
    rc_b, dt_b = run_harbor_job("tb41_smoke2", "terminal-bench/terminal-bench@4.1.0", TB41_SMOKE_2, 2, k=1)
    g_b = grade_job("tb41_smoke2", TB41_SMOKE_2)
    g_b.update(rc=rc_b, wall_s=dt_b, effective_n=2, var_free_after_gib=var_free_gib())
    status["stages"]["0B_tb41_smoke2"] = g_b
    save_status(status)

    # --- Stage 0C-1: TB2.1 heldout_base 2-task repair under 699dd65 ---
    status["current_stage"] = "0C1_tb21_repair2"
    save_status(status)
    rc_c1, dt_c1 = run_harbor_job("tb21_base_repair2", "terminal-bench/terminal-bench-2-1", TB21_REPAIR_2, 2, k=1)
    g_c1 = grade_job("tb21_base_repair2", TB21_REPAIR_2)
    g_c1.update(rc=rc_c1, wall_s=dt_c1, effective_n=2, var_free_after_gib=var_free_gib())
    status["stages"]["0C1_tb21_repair2"] = g_c1
    save_status(status)

    # Gate 0C-2 on 0B passing (TB4.1 image pull + grading must work!)
    if g_b["missing"] > 0:
        status["current_stage"] = "stopped_0B_tb41_smoke_failed"
        save_status(status)
        print("[stage0] STOP: 0B TB4.1 smoke had missing trials; skipping 0C-2.", flush=True)
        return 1

    # Choose n=8 if 0A had 0 infra failures and /var > 40 GiB, else safe fallback n=4
    target_n = 8 if (g_a["missing"] == 0 and len(g_a["infra_errors"]) == 0 and var_free_gib() > 40.0) else 4
    status["current_stage"] = "0C2_tb41_base_core30"
    save_status(status)
    eff_c2 = adaptive_concurrency(target_n)
    rc_c2, dt_c2 = run_harbor_job("tb41_base_core30", "terminal-bench/terminal-bench@4.1.0", TB41_CORE_30, eff_c2, k=1)
    g_c2 = grade_job("tb41_base_core30", TB41_CORE_30)

    # One automatic repair pass at n=2 if any infra_failure missing
    if g_c2["missing_tasks"]:
        print(f"[stage0] Repairing {len(g_c2['missing_tasks'])} missing TB4.1 Core-30 tasks at n=2...", flush=True)
        rc_r, dt_r = run_harbor_job("tb41_base_core30_rep1", "terminal-bench/terminal-bench@4.1.0", g_c2["missing_tasks"], 2, k=1)
        merge_repair_into("tb41_base_core30", "tb41_base_core30_rep1", g_c2["missing_tasks"])
        g_c2 = grade_job("tb41_base_core30", TB41_CORE_30)
        g_c2["repair_wall_s"] = dt_r
        g_c2["repair_rc"] = rc_r

    g_c2.update(rc=rc_c2, wall_s=dt_c2, effective_n=eff_c2, var_free_after_gib=var_free_gib())
    status["stages"]["0C2_tb41_base_core30"] = g_c2
    status["current_stage"] = "completed"
    save_status(status)
    print("[stage0] ALL STAGE 0 TASKS COMPLETED!", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
