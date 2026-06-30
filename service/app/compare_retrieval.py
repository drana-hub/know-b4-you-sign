"""The Phase 2 experiment: which chunking strategy + embedding model retrieves best?

Run it (after seeding the knowledge base) from the service/ folder with:

    uv run python -m app.compare_retrieval

HOW IT WORKS:
  We have a small TEST SET of realistic clause snippets, each LABELLED with the
  knowledge entry that SHOULD be retrieved for it. For every combination of
  (chunking strategy x embedding model), we run each test query through retrieval
  and check whether the right entry came back. Two simple metrics:

    recall@k : fraction of test queries where the correct entry was in the top K.
               (Did we find it at all?)
    MRR      : Mean Reciprocal Rank — averages 1/position of the correct entry
               (1.0 if it was always #1, 0.5 if always #2, ...). Rewards ranking
               the right answer higher, not just including it.

This is your first taste of EVALUATION — measuring quality with numbers instead
of vibes. Phase 3 builds a much bigger version of this idea.
"""

import asyncio

from . import retrieval
from .chunking import CHUNKING_STRATEGIES
from .db import SessionLocal
from .embeddings import EMBEDDING_MODELS

# How many results we look at. (Matches the live setting's spirit.)
K = 4

# The labelled test set. Each query is paraphrased clause language (NOT copied
# from the knowledge base), and `expected` is the entry key that should match.
# Add your own to make the evaluation stronger.
TEST_SET = [
    {"query": "This subscription renews automatically every year unless you cancel before the deadline.", "expected": "auto_renewal"},
    {"query": "Any dispute must be settled by binding arbitration instead of in court.", "expected": "mandatory_arbitration"},
    {"query": "You agree not to bring or join any class or representative action.", "expected": "class_action_waiver"},
    {"query": "The parties give up their right to a trial by jury.", "expected": "jury_trial_waiver"},
    {"query": "In no event shall the company's liability exceed the fees paid in the prior month.", "expected": "liability_limitation"},
    {"query": "You release the provider from all liability for any injury arising from using the facilities.", "expected": "liability_waiver"},
    {"query": "You agree to indemnify and hold the company harmless from any third-party claims.", "expected": "indemnification"},
    {"query": "We may change these terms at any time at our sole discretion.", "expected": "unilateral_change"},
    {"query": "Ending the lease before the term is up triggers a fee equal to two months of rent.", "expected": "early_termination_fee"},
    {"query": "A charge of seventy-five dollars applies for any rent paid after the fifth of the month.", "expected": "late_fee"},
    {"query": "The booking deposit will not be returned under any circumstances.", "expected": "non_refundable_deposit"},
    {"query": "The landlord may enter the unit at any time without giving notice.", "expected": "landlord_entry"},
    {"query": "Upon any default, the lender may declare the entire unpaid balance immediately due.", "expected": "acceleration_clause"},
    {"query": "A penalty applies if the borrower repays the loan ahead of schedule.", "expected": "prepayment_penalty"},
    {"query": "The interest rate may adjust each quarter based on a published index.", "expected": "variable_interest"},
    {"query": "The employee may not work for a competitor within fifty miles for two years after leaving.", "expected": "non_compete"},
    {"query": "All inventions the employee creates during employment belong to the company.", "expected": "ip_assignment"},
    {"query": "We may share your personal information with third-party advertising partners.", "expected": "data_sharing"},
]


async def evaluate(session, strategy: str, model: str) -> tuple[float, float]:
    """Return (recall@K, MRR) for one combination over the whole test set."""
    hits = 0  # how many queries found the right entry in the top K
    reciprocal_rank_total = 0.0  # sum of 1/position for the correct entries

    for case in TEST_SET:
        results = await retrieval.retrieve(
            session, query_text=case["query"], strategy=strategy, model=model, k=K
        )
        # The keys we got back, best match first.
        keys = [r.key for r in results]

        if case["expected"] in keys:
            hits = hits + 1
            position = keys.index(case["expected"]) + 1  # +1 so the top result is "1", not "0"
            reciprocal_rank_total = reciprocal_rank_total + (1.0 / position)

    n = len(TEST_SET)
    recall = hits / n
    mrr = reciprocal_rank_total / n
    return recall, mrr


async def main() -> None:
    async with SessionLocal() as session:
        print(f"Comparing retrieval over {len(TEST_SET)} test clauses (top-{K}).\n")
        print(f"{'strategy':14s}{'model':9s}{'recall@' + str(K):11s}{'MRR':6s}")
        print("-" * 40)

        best_score = None
        best_combo = None

        for strategy in CHUNKING_STRATEGIES:
            for model in EMBEDDING_MODELS:
                recall, mrr = await evaluate(session, strategy, model)
                print(f"{strategy:14s}{model:9s}{recall:<11.2f}{mrr:<6.2f}")

                # Rank combos by recall first, then MRR as the tie-breaker. Python
                # compares tuples item by item, so (recall, mrr) does exactly that.
                score = (recall, mrr)
                if best_score is None or score > best_score:
                    best_score = score
                    best_combo = (strategy, model)

        print("-" * 40)
        if best_combo is not None:
            strategy, model = best_combo
            print(f"\nBest combination: strategy='{strategy}', model='{model}'.")
            print("Set retrieval_strategy / retrieval_model in app/config.py (or .env)")
            print("to use this combination for the live analysis.")


if __name__ == "__main__":
    asyncio.run(main())
