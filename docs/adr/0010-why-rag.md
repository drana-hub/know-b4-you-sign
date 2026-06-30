# 0010 — Add RAG to ground flags in a knowledge base

Status: Accepted · Phase 2

## Context
Through Phase 1, when Claude flagged a clause its explanation came entirely from
the model's training ("parametric knowledge"). That works, but it can't cite a
source, can drift or hallucinate, and can't be corrected without changing models.
We want explanations we control and can point to.

## Decision
Add **Retrieval-Augmented Generation (RAG)**. We keep a curated knowledge base of
clause explainers, and at analysis time we **retrieve the most relevant entries
and inject them into the prompt**. The model grounds its explanations in that
material and cites which entries support each flag.

## Why
- **Grounding + citations.** Each flag can now reference a real source the reader
  (and we) can inspect. That's the product's "show your work" promise, made
  concrete.
- **Controllable knowledge.** We improve the system by editing a file
  (`app/knowledge/clause_knowledge.py`) and re-seeding — no retraining, no model
  swap.
- **Less hallucination on the explanation.** The model is steered toward vetted
  reference text rather than inventing rationale.
- **Curated, not scraped.** A hand-authored knowledge base keeps Phase 2 in
  scope, gives clean citation labels, and lets us *plant known answers* to
  measure retrieval quality (ADR 0012).

## Alternatives considered
- **Fine-tuning a model on clause knowledge.** Far more expensive and slower to
  iterate; you can't cite a source from fine-tuned weights. RAG gives editable,
  citable knowledge for a fraction of the effort.
- **Stuffing all knowledge into every prompt (no retrieval).** Simple, but it
  wastes tokens, dilutes the prompt with irrelevant entries, and doesn't scale as
  the knowledge base grows. Retrieval sends only what's relevant.
- **A public contract corpus (e.g. scraped ToS / CUAD).** More "real," but messy,
  licensing-laden, and overkill for the learning goal. Curated entries are the
  right size for Phase 2.

## Tradeoffs
- **More moving parts:** embeddings, a vector store, a retrieval step, and a
  seeding pipeline. Mitigated by keeping each piece small and well-commented, and
  by graceful fallback (if retrieval fails, analysis still runs ungrounded).
- **Retrieval can miss or mis-rank.** That's exactly why we *measure* it (ADR
  0012) rather than assume it works.
- **A citation is only as good as the knowledge base.** Garbage in, garbage out —
  so the KB content is part of the product, not an afterthought.
