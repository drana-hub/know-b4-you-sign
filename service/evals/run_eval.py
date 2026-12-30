"""The eval runner — runs the whole pipeline on every test doc and scores it.

Run it (from the service/ folder) with:

    uv run python -m evals.run_eval

For each document in the dataset it:
  1. runs RETRIEVAL and records whether the planted clauses were surfaced,
  2. runs the real ANALYSIS pipeline,
  3. computes DETECTION precision/recall (predicted clause-types vs. expected),
  4. asks the LLM JUDGE to score each explanation's quality,
then prints a scorecard and exits 0 (all good) or 1 (a check failed). That exit
code is what a CI regression gate will key off later.

NEW TO PYTHON? `sys.exit(1)` ends the program with a non-zero "exit code", which
is the universal Unix signal for "something failed" — CI systems read it to
decide whether to block a change.
"""

import asyncio
import json
import sys
from datetime import date
from pathlib import Path

from app import analyzer, retrieval
from app.analyzer import AnalyzeError
from app.config import settings
from app.db import SessionLocal
from evals import metrics
from evals.dataset import EVAL_DOCS
from evals.judge import judge_document

# BASELINE THRESHOLDS — the quality floor. The eval "fails" (exit code 1) if we
# drop below any of these. Set them where you are today, then they protect you
# from regressions: a change that makes scores worse will trip the gate.
# Set just UNDER the measured baseline (precision/recall/F1 ~0.97, retrieval
# ~0.97, judge ~4.6), with headroom so the non-deterministic LLM can wobble a few
# points run-to-run without tripping a false alarm in CI. Retrieval is
# deterministic (vector math), so its floor can sit closer to the real number.
MIN_DETECTION_RECALL = 0.90
MIN_DETECTION_PRECISION = 0.85
MIN_RETRIEVAL_RECALL = 0.90
MIN_JUDGE_AVG = 4.0


# How many contracts to run at the same time. Most of the time is spent waiting for
# the models, so this is much faster; a small number stays inside rate limits.
CONCURRENCY = 6


async def evaluate_doc(doc: dict, slots: asyncio.Semaphore) -> dict:
    """Run the real pipeline on ONE contract and return its raw counts."""
    expected = set(doc["expected"])  # the ground-truth clause types
    errors = []

    # Each contract gets its own database session: a session cannot be shared
    # between tasks that run at the same time.
    async with slots, SessionLocal() as session:
        # --- 1. Retrieval relevance --------------------------------------
        try:
            retrieved = await retrieval.retrieve(
                session,
                doc["text"],
                strategy=settings.retrieval_strategy,
                model=settings.retrieval_model,
                k=settings.retrieval_top_k,
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(f"retrieval failed: {exc}")
            retrieved = []
        found, total = metrics.retrieval_hits(expected, [r.key for r in retrieved])
        row = {"id": doc["id"], "found": found, "total": total, "errors": errors, "counts": None}

        # --- 2. Run the real analysis ------------------------------------
        try:
            result = await analyzer.analyze_document(doc["text"], doc["document_type"], retrieved)
        except AnalyzeError as exc:
            errors.append(f"analysis failed: {exc}")
            print(f"  {doc['id']}: {'; '.join(errors)}", flush=True)
            return row

        # --- 3. Detection: what clause-types did we flag? ----------------
        # We treat the KB keys cited by red/amber flags as our "predictions".
        predicted = {
            ref.key
            for flag in result.flagged_clauses
            if flag.severity in ("red", "amber")
            for ref in flag.references
        }
        row["counts"] = metrics.detection_counts(expected, predicted)
        row["missed"] = sorted(expected - predicted)
        row["false_alarms"] = sorted(predicted - expected)

        # --- 4. Explanation quality via the LLM judge --------------------
        try:
            scores = await judge_document(doc["text"], result.flagged_clauses)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"judge failed: {exc}")
            scores = []
        row["scores"] = [float(s["score"]) for s in scores]
        print(f"  {doc['id']}: {'; '.join(errors) or 'done'}", flush=True)
        return row


async def main() -> int:
    # The model's answers vary a little between runs, so one run can look better or
    # worse than the app really is. `run_eval 3` repeats the whole set three times
    # and adds up the counts. CI uses one run, which is cheaper.
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    print(f"Evaluating {len(EVAL_DOCS)} documents x {runs}, {CONCURRENCY} at a time ...\n", flush=True)
    slots = asyncio.Semaphore(CONCURRENCY)
    rows = await asyncio.gather(*[evaluate_doc(doc, slots) for doc in EVAL_DOCS * runs])

    # Add up the raw counts first, then compute the rates ("micro-average"), so
    # each clause counts equally whichever document it came from.
    scored = [r for r in rows if r["counts"] is not None]
    total_tp = sum(r["counts"][0] for r in scored)
    total_fp = sum(r["counts"][1] for r in scored)
    total_fn = sum(r["counts"][2] for r in scored)
    retrieval_found = sum(r["found"] for r in rows)
    retrieval_total = sum(r["total"] for r in rows)
    judge_scores = [s for r in scored for s in r["scores"]]

    # --- Aggregate the overall numbers -----------------------------------
    precision, recall, f1 = metrics.precision_recall_f1(total_tp, total_fp, total_fn)
    retrieval_recall = (
        retrieval_found / retrieval_total if retrieval_total > 0 else 0.0
    )
    judge_avg = metrics.average(judge_scores)

    # --- Print the scorecard ---------------------------------------------
    print("\nPer-document detection (TP=correct FP=false-alarm FN=miss):")
    for r in scored:
        tp, fp, fn = r["counts"]
        detail = "".join(
            f"  {label}: {', '.join(r[key])}"
            for label, key in (("missed", "missed"), ("false alarm", "false_alarms"))
            if r[key]
        )
        print(f"  {r['id']:34s} TP={tp} FP={fp} FN={fn}  retrieved {r['found']}/{r['total']}{detail}")

    print("\n=== OVERALL ===")
    print(f"Detection precision  : {precision:.2f}   (TP={total_tp} FP={total_fp} FN={total_fn})")
    print(f"Detection recall     : {recall:.2f}")
    print(f"Detection F1         : {f1:.2f}")
    print(
        f"Retrieval recall     : {retrieval_recall:.2f}   "
        f"({retrieval_found}/{retrieval_total} planted clauses retrieved)"
    )
    print(f"Explanation quality  : {judge_avg:.2f} / 5   (judged {len(judge_scores)} flags)")

    # --- The gate: pass or fail against the thresholds -------------------
    checks = {
        # A contract that failed to run must not quietly drop out of the scores.
        "every document scored": not any(r["errors"] for r in rows),
        "detection recall": recall >= MIN_DETECTION_RECALL,
        "detection precision": precision >= MIN_DETECTION_PRECISION,
        "retrieval recall": retrieval_recall >= MIN_RETRIEVAL_RECALL,
        "explanation quality": judge_avg >= MIN_JUDGE_AVG,
    }
    print("\n=== GATE ===")
    for name, ok in checks.items():
        print(f"  {'PASS' if ok else 'FAIL'}  {name}")

    all_ok = all(checks.values())

    # Keep the scores, so the README and the website quote a real run.
    summary = {
        "date": date.today().isoformat(),
        "embedding_model": settings.retrieval_model,
        "documents": len(EVAL_DOCS),
        "runs": runs,
        "scored_documents": len(scored),
        "planted_clauses": retrieval_total,
        "true_positives": total_tp,
        "false_positives": total_fp,
        "false_negatives": total_fn,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "retrieval_found": retrieval_found,
        "retrieval_recall": round(retrieval_recall, 3),
        "judge_average": round(judge_avg, 2),
        "judged_flags": len(judge_scores),
        "passed": all_ok,
    }
    Path(__file__).with_name("latest_result.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\n{'ALL CHECKS PASSED ✅' if all_ok else 'SOME CHECKS FAILED ❌'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    # asyncio.run returns whatever main() returns; we pass it to sys.exit so the
    # process exit code reflects pass (0) or fail (1).
    sys.exit(asyncio.run(main()))
