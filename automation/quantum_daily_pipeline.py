#!/usr/bin/env python3
"""Daily VQCC frontier updater + submitter.

Fetches the latest public picks dataset, updates the local status notebook/state,
builds a verified `submission.zip` with vqcc_picks, and submits enough times to
reach at least `--daily-target` (default 2) submissions per UTC day (bounded by
the competition's daily limit). Designed to run safely from cron/systemd/timer.

Usage:
  KAGGLE_API_TOKEN=... python automation/quantum_daily_pipeline.py
  python automation/quantum_daily_pipeline.py --dry-run
  python automation/quantum_daily_pipeline.py --repo /path/to/repo --push
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATE_DIR = ROOT / "automation" / "state"
CACHE_DIR = ROOT / "automation" / "cache"
LOG_DIR = ROOT / "automation" / "logs"
STATE_FILE = STATE_DIR / "quantum_daily_state.json"
NOTEBOOK_FILE = STATE_DIR / "quantum_daily_status.ipynb"

COMPETITION = "google-verifiable-quantum-circuit-compilation"
PICKS_DATASET = "manwithacat/vqcc-apache-public-picks"
REFERENCE_COST = {
    "invsqrt": 2076774.233715282,
    "dqi": 24439463583672.93,
    "chemistry": 3355599588.3155365,
}


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text())
    except Exception:
        return default


def save_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n")
    tmp.replace(path)


def log(msg: str, log_path: Path | None = None) -> None:
    line = f"[{now_utc()}] {msg}"
    print(line, flush=True)
    if log_path is not None:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a") as f:
            f.write(line + "\n")


def get_kaggle_api():
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    return api


def download_latest_picks(cache_dir: Path) -> tuple[Path, str]:
    """Download and extract latest public picks; return (extracted_root, zip_sha256)."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    tmp_zip = cache_dir / "vqcc-apache-public-picks.zip"
    # Prefer the API downloader so cron does not depend on PATH.
    from kaggle.api.kaggle_api_extended import KaggleApi

    api = KaggleApi()
    api.authenticate()
    if tmp_zip.exists():
        tmp_zip.unlink()
    api.dataset_download_files(PICKS_DATASET, path=str(cache_dir), unzip=False, quiet=True)
    # API downloads as <dataset>.zip; locate newest zip.
    zips = sorted(cache_dir.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not zips:
        raise RuntimeError("picks dataset download produced no zip")
    src_zip = zips[0]
    if src_zip != tmp_zip:
        shutil.copyfile(src_zip, tmp_zip)
    digest = sha256_file(tmp_zip)
    extract_dir = cache_dir / "picks_extracted"
    if extract_dir.exists():
        shutil.rmtree(extract_dir)
    extract_dir.mkdir(parents=True)
    subprocess.run(["unzip", "-q", "-o", str(tmp_zip), "-d", str(extract_dir)], check=True)
    # Find vqcc_picks.py root.
    hits = sorted(extract_dir.rglob("vqcc_picks.py"))
    if not hits:
        raise RuntimeError("vqcc_picks.py not found in extracted dataset")
    return hits[0].parent, digest


def fetch_public_updates(api, state: dict) -> list[dict]:
    """Record newest public kernels in the competition; does not execute their code."""
    try:
        ks = api.kernels_list(competition=COMPETITION, sort_by="dateRun", page_size=30)
    except Exception as e:
        log(f"public kernel scan failed: {e}")
        return state.get("public_updates", [])
    updates = []
    for k in ks[:25]:
        ref = getattr(k, "ref", None)
        if not ref:
            continue
        updates.append({
            "ref": ref,
            "title": getattr(k, "title", None),
            "author": getattr(k, "author", None),
            "lastRunTime": str(getattr(k, "last_run_time", None)),
            "totalVotes": getattr(k, "total_votes", None),
        })
    state["public_updates"] = updates
    state["last_public_scan_utc"] = now_utc()
    return updates


def build_candidate(vp_root: Path, out_zip: Path, state: dict, logp: Path) -> dict:
    """Build submission.zip from latest picks with hash checking."""
    sys.path.insert(0, str(vp_root))
    import vqcc_picks as vp  # type: ignore

    picks = vp.best_all()
    info = {}
    for t, p in picks.items():
        info[t] = {
            "task": t,
            "sha12": p["sha12"],
            "sha256": p["sha256"],
            "author": p["author"],
            "title": p["title"],
            "source": p["source"],
            "version": p["version"],
            "ranking_cost": p["ranking_cost"],
            "ranking_basis": p["ranking_basis"],
            "ratio_vs_reference": p["ratio_vs_reference"],
            "qubits": p["qubits"],
        }
    gm = float(vp.gm(picks))
    out_zip.parent.mkdir(parents=True, exist_ok=True)
    if out_zip.exists():
        out_zip.unlink()
    # write_submission requires output path; it writes exactly basename submission.zip
    if out_zip.name != "submission.zip":
        tmp_dir = out_zip.parent / "_tmp_submit"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        tmp_zip = tmp_dir / "submission.zip"
        vp.write_submission(str(tmp_zip), picks=picks, show_credits=False)
        shutil.copyfile(tmp_zip, out_zip)
    else:
        vp.write_submission(str(out_zip), picks=picks, show_credits=False)
    digest = sha256_file(out_zip)
    log(f"candidate built: GM={gm:.9f} sha256={digest[:16]} size={out_zip.stat().st_size}", logp)
    return {"picks": info, "projected_gm": gm, "submission_sha256": digest, "size_bytes": out_zip.stat().st_size}


def update_status_notebook(state: dict) -> None:
    """Write a small human-readable Jupyter notebook with current frontier/state."""
    cells = []
    cells.append(("markdown", "# Quantum Competition Daily Frontier\n\n"
                  f"Last updated: `{state.get('updated_utc', now_utc())}`\n\n"
                  "This notebook is refreshed by `automation/quantum_daily_pipeline.py`. "
                  "It records the latest public frontier picks, hashes, projected score, "
                  "public code/kernel scan, and submission ledger.\n"))
    picks = state.get("latest_candidate", {}).get("picks", {})
    lines = ["## Latest public picks\n", "| task | sha12 | author | ranking cost | qubits |", "|---|---|---|---:|---:|"]
    for t in ("invsqrt", "dqi", "chemistry"):
        p = picks.get(t, {})
        lines.append(f"| {t} | `{p.get('sha12','?')}` | {p.get('author','?')} | {p.get('ranking_cost','?')} | {p.get('qubits','?')} |")
    lines.append("\nProjected geometric mean: **%s**\n" % state.get("latest_candidate", {}).get("projected_gm"))
    cells.append(("markdown", "\n".join(lines)))
    code = (
        "import json\nfrom pathlib import Path\n"
        "state = json.loads(Path('automation/state/quantum_daily_state.json').read_text())\n"
        "print('projected_gm:', state.get('latest_candidate', {}).get('projected_gm'))\n"
        "print('submissions:', state.get('submissions', [])[-5:])\n"
        "print('last public scan:', state.get('last_public_scan_utc'))\n"
    )
    cells.append(("code", code))
    nb = {
        "cells": [],
        "metadata": {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                     "language_info": {"name": "python", "version": "3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }
    for idx, (ctype, src) in enumerate(cells):
        if ctype == "markdown":
            nb["cells"].append({"cell_type": "markdown", "id": f"cell{idx}", "metadata": {}, "source": src})
        else:
            nb["cells"].append({"cell_type": "code", "id": f"cell{idx}", "metadata": {}, "execution_count": None,
                                "outputs": [], "source": src})
    NOTEBOOK_FILE.parent.mkdir(parents=True, exist_ok=True)
    NOTEBOOK_FILE.write_text(json.dumps(nb, indent=1) + "\n")


def submissions_today(api) -> list[dict]:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    try:
        subs = api.competition_submissions(COMPETITION)
    except Exception as e:
        log(f"could not list submissions: {e}")
        return []
    out = []
    for s in subs:
        # API objects expose date/status/publicScore/ref; handle dict/object.
        d = s.to_dict() if hasattr(s, "to_dict") else (s.__dict__ if not isinstance(s, dict) else s)
        date = str(d.get("date") or d.get("submissionDate") or "")
        # kaggle API dates are UTC-ish strings; match YYYY-MM-DD prefix
        if date.startswith(today):
            out.append({
                "ref": d.get("ref"),
                "date": date,
                "status": str(d.get("status")),
                "publicScore": d.get("publicScore"),
                "fileName": d.get("fileName"),
                "description": d.get("description"),
            })
    return out


def submit_candidate(api, candidate_zip: Path, message: str, logp: Path) -> dict:
    limit = api.competition_get_submission_limits(COMPETITION)
    if not getattr(limit, "num_allowed_now", 0):
        raise RuntimeError(f"no submission slots allowed now: {limit}")
    log(f"submitting {candidate_zip.name} ({sha256_file(candidate_zip)[:16]}) message={message}", logp)
    # API requires basename submission.zip; candidate_zip is named submission.zip.
    resp = api.competition_submit(str(candidate_zip), message, COMPETITION, quiet=True)
    ref = getattr(resp, "ref", None)
    log(f"submitted ref={ref}", logp)
    record = {"ref": ref, "submitted_utc": now_utc(), "message": message,
              "candidate_sha256": sha256_file(candidate_zip), "status": "PENDING"}
    # Poll until terminal or timeout.
    deadline = time.time() + 900
    while ref and time.time() < deadline:
        try:
            subs = api.competition_submissions(COMPETITION)
            for s in subs:
                d = s.to_dict() if hasattr(s, "to_dict") else (s.__dict__ if not isinstance(s, dict) else s)
                if str(d.get("ref")) == str(ref):
                    record["status"] = str(d.get("status"))
                    record["publicScore"] = d.get("publicScore")
                    if "COMPLETE" in record["status"] or "ERROR" in record["status"]:
                        return record
        except Exception as e:
            log(f"poll error: {e}", logp)
        time.sleep(15)
    return record


def git_sync(repo_root: Path, logp: Path) -> None:
    if not (repo_root / ".git").exists():
        log("git sync skipped: no .git", logp)
        return
    try:
        subprocess.run(["git", "-C", str(repo_root), "add", "automation/state"], check=True)
        status = subprocess.run(["git", "-C", str(repo_root), "status", "--porcelain"], capture_output=True, text=True)
        if status.stdout.strip():
            subprocess.run(["git", "-C", str(repo_root), "commit", "-m", f"daily frontier update {now_utc()}"], check=True)
        remote = subprocess.run(["git", "-C", str(repo_root), "remote"], capture_output=True, text=True).stdout.strip()
        if remote:
            subprocess.run(["git", "-C", str(repo_root), "push", "origin", "HEAD"], check=True)
            log("git sync pushed", logp)
        else:
            log("git sync: no remote configured", logp)
    except Exception as e:
        log(f"git sync failed: {e}", logp)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--daily-target", type=int, default=2)
    ap.add_argument("--max-attempts", type=int, default=5)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--repo", type=Path, default=ROOT)
    ap.add_argument("--no-public-scan", action="store_true")
    ap.add_argument("--push", action="store_true")
    args = ap.parse_args()

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logp = LOG_DIR / "quantum_daily_pipeline.log"
    state = load_json(STATE_FILE, {"submissions": [], "created_utc": now_utc()})
    state.setdefault("submissions", [])

    api = get_kaggle_api()
    if not args.no_public_scan:
        fetch_public_updates(api, state)

    vp_root, zip_sha = download_latest_picks(CACHE_DIR)
    candidate_zip = CACHE_DIR / "candidate_public" / "submission.zip"
    cand = build_candidate(vp_root, candidate_zip, state, logp)
    cand["picks_dataset_zip_sha256"] = zip_sha
    cand["updated_utc"] = now_utc()
    state["latest_candidate"] = cand
    state["picks_dataset"] = PICKS_DATASET
    state["picks_dataset_zip_sha256"] = zip_sha
    state["updated_utc"] = now_utc()

    # Keep only the current best candidate metadata/history.
    best_gm = state.get("best_projected_gm")
    if best_gm is None or cand["projected_gm"] >= best_gm:
        state["best_projected_gm"] = cand["projected_gm"]
        state["best_submission_sha256"] = cand["submission_sha256"]
    else:
        log(f"latest picks GM {cand['projected_gm']:.9f} below recorded best {best_gm:.9f}; still using latest verified picks for daily submission", logp)

    update_status_notebook(state)

    if args.dry_run:
        log("dry-run: skipping submission", logp)
        save_json(STATE_FILE, state)
        return 0

    today_subs = submissions_today(api)
    log(f"submissions found today: {len(today_subs)} {[s.get('ref') for s in today_subs]}", logp)
    attempts = 0
    today_count = len(today_subs)
    while today_count < args.daily_target and attempts < args.max_attempts:
        attempts += 1
        limit = api.competition_get_submission_limits(COMPETITION)
        if not getattr(limit, "num_allowed_now", 0):
            log(f"daily allowance exhausted before target: {limit}", logp)
            break
        message = f"daily auto-update {now_utc()} slot {today_count + 1}/{args.daily_target} picks={cand['picks']['invsqrt']['sha12']}/{cand['picks']['dqi']['sha12']}/{cand['picks']['chemistry']['sha12']} gm={cand['projected_gm']:.6f}"
        try:
            rec = submit_candidate(api, candidate_zip, message, logp)
        except Exception as e:
            log(f"submission attempt failed: {e}", logp)
            time.sleep(20)
            continue
        state["submissions"].append(rec)
        save_json(STATE_FILE, state)
        # Count today's actual submissions after submission; loops until target.
        try:
            today_count = len(submissions_today(api))
        except Exception:
            today_count += 1

    state["updated_utc"] = now_utc()
    save_json(STATE_FILE, state)
    update_status_notebook(state)
    if args.push:
        git_sync(args.repo, logp)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
