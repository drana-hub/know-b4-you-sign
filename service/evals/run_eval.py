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
import sys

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


async def main() -> int:
    async with SessionLocal() as session:
        # Running totals across ALL documents (we "micro-average": add up the raw
        # counts first, then compute the rates at the end — that weights each
        # clause equally, regardless of which document it came from).
        total_tp = 0
        total_fp = 0
        total_fn = 0
        retrieval_found = 0
        retrieval_total = 0
        judge_scores: list[float] = []
        per_doc = []

        # A header + a per-document progress line, so you can SEE it working.
        # Without this the script runs silently for minutes and looks frozen.
        # `flush=True` forces each line to appear immediately instead of being
        # buffered until the end.
        print(
            f"Evaluating {len(EVAL_DOCS)} documents — this runs the real pipeline "
            "(retrieval + Claude + the Sonnet judge),\nso allow a few seconds per "
            "document.\n",
            flush=True,
        )

        for i, doc in enumerate(EVAL_DOCS, start=1):
            print(f"  [{i}/{len(EVAL_DOCS)}] {doc['id']} ...", flush=True)
            expected = set(doc["expected"])  # the ground-truth clause types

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
                print(f"[{doc['id']}] retrieval failed: {exc}")
                retrieved = []
            retrieved_keys = [r.key for r in retrieved]
            found, total = metrics.retrieval_hits(expected, retrieved_keys)
            retrieval_found += found
            retrieval_total += total

            # --- 2. Run the real analysis ------------------------------------
            try:
                result = await analyzer.analyze_document(
                    doc["text"], doc["document_type"], retrieved
                )
            except AnalyzeError as exc:
                print(f"[{doc['id']}] analysis failed: {exc}")
                continue  # skip this doc's detection/judge, move on

            # --- 3. Detection: what clause-types did we flag? ----------------
            # We treat the KB keys cited by red/amber flags as our "predictions".
            predicted = set()
            for flag in result.flagged_clauses:
                if flag.severity == "red" or flag.severity == "amber":
                    for ref in flag.references:
                        predicted.add(ref.key)
            tp, fp, fn = metrics.detection_counts(expected, predicted)
            total_tp += tp
            total_fp += fp
            total_fn += fn

            # --- 4. Explanation quality via the LLM judge --------------------
            try:
                scores = await judge_document(doc["text"], result.flagged_clauses)
            except Exception as exc:  # noqa: BLE001
                print(f"[{doc['id']}] judge failed: {exc}")
                scores = []
            for s in scores:
                judge_scores.append(float(s["score"]))

            p, r, f1 = metrics.precision_recall_f1(tp, fp, fn)
            # Keep the raw counts too, so the per-doc table can show them — that
            # removes the ambiguity where a benign doc's "P=0.00" could mean either
            # "perfect (0 flags)" or "over-flagged (some false positives)".
            per_doc.append((doc["id"], tp, fp, fn, p, r, f1, found, total))

        # --- Aggregate the overall numbers -----------------------------------
        precision, recall, f1 = metrics.precision_recall_f1(total_tp, total_fp, total_fn)
        retrieval_recall = (
            retrieval_found / retrieval_total if retrieval_total > 0 else 0.0
        )
        judge_avg = metrics.average(judge_scores)

        # --- Print the scorecard ---------------------------------------------
        print("\nPer-document detection (TP=correct FP=false-alarm FN=miss; P/R/F1):")
        for doc_id, tp, fp, fn, p, r, f1d, found, total in per_doc:
            print(
                f"  {doc_id:34s} TP={tp} FP={fp} FN={fn}"
                f"  P={p:.2f} R={r:.2f} F1={f1d:.2f}"
                f"   retrieved {found}/{total}"
            )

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
            "detection recall": recall >= MIN_DETECTION_RECALL,
            "detection precision": precision >= MIN_DETECTION_PRECISION,
            "retrieval recall": retrieval_recall >= MIN_RETRIEVAL_RECALL,
            "explanation quality": judge_avg >= MIN_JUDGE_AVG,
        }
        print("\n=== GATE ===")
        for name, ok in checks.items():
            print(f"  {'PASS' if ok else 'FAIL'}  {name}")

        all_ok = all(checks.values())
        print(f"\n{'ALL CHECKS PASSED ✅' if all_ok else 'SOME CHECKS FAILED ❌'}")
        return 0 if all_ok else 1


if __name__ == "__main__":
    # asyncio.run returns whatever main() returns; we pass it to sys.exit so the
    # process exit code reflects pass (0) or fail (1).
    sys.exit(asyncio.run(main()))
