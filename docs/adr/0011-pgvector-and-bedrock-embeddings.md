# 0011 — pgvector for the vector store, AWS Bedrock for embeddings

Status: pgvector accepted; Bedrock replaced by [0018](0018-cloudflare-workers-ai-embeddings.md) · Phase 2

## Context
RAG needs two new capabilities: turning text into vectors (embeddings), and
storing + searching those vectors by similarity (a vector store).

## Decision
- **Vector store: pgvector** — the Postgres extension. Our embeddings live in the
  same database as everything else, searched with SQL.
- **Embeddings: AWS Bedrock** — compared across **Amazon Titan Text Embeddings
  v2** and **Cohere Embed English v3** (both 1024-dimensional).

## Why
- **pgvector keeps it one system.** We already run Postgres (Phase 1). pgvector
  adds vector columns and similarity operators (`<=>` cosine distance) without
  standing up a separate vector database (Pinecone, Weaviate, etc.). One database
  to run, back up, and reason about. It also sets up Phase 4 cleanly (managed
  Postgres on AWS RDS supports pgvector).
- **Bedrock aligns with the AWS direction.** The project is deliberately going
  deep on AWS, and embeddings are a gentle first Bedrock use case (a single
  `invoke_model` call) before the larger AWS surface in Phase 4.
- **Two models, one provider.** Titan and Cohere are both available through one
  Bedrock client, both output 1024-dim vectors, so the comparison is apples-to-
  apples and the database schema stays a single fixed-size column.
- **Credentials the AWS way.** boto3 reads AWS credentials from the standard
  chain (`~/.aws` / env), so secret keys stay out of our app config — only the
  region is configured.

## Alternatives considered
- **A dedicated vector DB (Pinecone/Weaviate/Qdrant).** More features at scale,
  but another service to run and pay for, and unnecessary for a curated KB of a
  few hundred chunks. pgvector is the right size and reuses what we have.
- **Voyage AI or OpenAI embeddings.** Both are fine (Voyage even has a legal-
  domain model). We chose Bedrock to build AWS depth, per the project's stated
  direction. The embeddings module is pluggable, so swapping providers later is
  localized to one file.
- **Local/open-source embeddings (sentence-transformers).** Free and offline, but
  pulls in a heavy PyTorch dependency and isn't the AWS skill we're building.

## Tradeoffs
- **AWS setup cost.** Bedrock needs an account, model-access enablement, and IAM
  credentials — more upfront setup than a single API key, and it means learning
  RAG and a bit of AWS at once. Accepted as deliberate AWS practice.
- **No vector index yet.** We do exact nearest-neighbor search (fine for a small
  KB). An approximate index (HNSW/IVFFlat) is a Phase-4 optimization when volume
  grows; noted, not built.
- **Tied to 1024-dim.** The chunk column is `Vector(1024)`. Swapping to a model
  with a different dimension would need a migration. Acceptable given both chosen
  models are 1024.
