---
title: 'Can a reader verify every claim?'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'en'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: 'Why Indexa separates file identity, parsing, indexing, citation anchors and claim origins before retrieval is built.'
---

A citation can look convincing while still being weak. If an answer says a claim is supported by a document, a reader should be able to open the exact passage, see its context, and know whether the sentence came from the source or from the model. Indexa is my local-first AI knowledge workspace, and it begins with that verification problem rather than with a chat box.

Indexa is currently at its engineering base: the data model, local service boundary and evaluation harness exist, while retrieval and user-facing research features come next. This note documents the decisions that must be settled before a polished answer interface can be trusted.

## Why a chunk ID is a weak citation

A typical retrieval pipeline splits documents into chunks, embeds the chunks, and stores their IDs beside generated sentences. That works until the chunk size changes, the embedding model is replaced, the parser is upgraded, or the original file is renamed or edited. Chunk boundaries are derived, and page numbers depend on the parser. A citation built on either one is a citation to a temporary processing artifact, not to the source.

Indexa instead treats a citation as a stable link into an immutable extraction. A `Chunk` is only a retrieval unit. No evidence item, claim or artifact version is allowed to point at a chunk ID.

## Architecture: identity, extraction and evidence are separate

```text
Tauri desktop shell
        | loopback HTTP + token
Python core / local API
        |
  identity chain + parser + index generation
        |
  SQLite metadata / outbox --- vector collection per KB
        |
  Claim -> EvidenceLink -> EvidenceSpan
             |
      ArtifactVersion
```

The desktop shell supervises one local Python core and talks to it over a loopback API with an explicit launch and authentication contract. That core owns the invariants: file identity, schema migrations, Knowledge Base isolation, index consistency and the evidence model. Vector search is an adapter beside the metadata store, not the system of record.

A Knowledge Base is the main security boundary. The MVP uses one SQLite database per installation, with `kb_id` enforced by schema and composite foreign keys, plus a startup schema audit and isolation canaries. Vectors are separated by KB collection. SQLite cannot provide row-level security, so the storage layer and tests have to enforce the scope until a server edition can add stronger tenancy controls.

## Three separations that prevent false citations

The first separation is between identity, parsing and indexing. The chain is `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`. Rename and move detection prefer native file identity, then content hash as a fallback; paths are only hints. Changing a file creates a new content version. Re-parsing creates a new extraction for the same version. Changing an embedding model or chunker creates a new index generation. None of those events silently rewrites an old citation.

The second separation is between an evidence anchor and a retrieval chunk. An evidence span records an immutable `extraction_id`, Unicode code-point offsets, a hash of the exact quoted text, and optional page or section metadata. If an extraction is missing or corrupted, the citation becomes invalid rather than being redirected to newer text. Referenced extractions cannot be deleted without an impact analysis and explicit confirmation.

The third separation is between what a source says and what the system concludes. Every claim has an immutable origin: source, AI or user. Relations such as supports, contradicts, qualifies, cites and mentions are typed links with a basis, strength, confidence and method version. Multi-hop AI conclusions require explicit inference steps, and a generated claim must never be displayed as a source claim. A verification record is required before a citation can appear as support.

That model is deliberately heavier than inline footnote numbers. It makes citation accuracy testable and preserves the difference between three questions that are often collapsed into one confidence score: did the extractor read the span correctly, is the relation reliable, and is the proposition itself likely true?

## What is implemented today

The current repository contains schema v1, migrations, schema and isolation audits, the local HTTP API and a Tauri shell that supervises the Python core. It also includes an evaluation harness with a 50-document corpus: 30 synthetic documents and 20 public slices. Manifest validation checks every committed document digest and every gold span against its document and quote hash.

Retrieval, reranking, single-turn answers with citations and the wider claim graph are not being presented as finished features. They are the next implementation gates. The claim-evidence ADR is accepted architecture, not a claim that a complete research assistant is already available.

## Open questions

Several decisions still need evidence:

- Should source claims be extracted at ingestion for every document, or only when a document enters a research workflow? Extraction at ingestion helps cross-document comparison but adds cost and latency.
- Which semantic verification method should publish support: an NLI model, an LLM judge, or a combination? What threshold is acceptable for citation precision?
- When should a `ClaimCluster` group equivalent claims across documents without erasing their original attribution?
- How much of the evidence graph should the first research interface expose? Citations alone are simpler, while an expandable evidence panel makes contradictions and uncertainty visible.
- How long should old extractions, snapshots and affected artifact versions be retained when storage is constrained?

## Design lesson

A trustworthy citation is not a decorative footnote. It is a versioned data structure that survives parsing, indexing and source changes, and it must preserve the difference between a source assertion and an AI inference. Retrieval quality matters, but verification quality is what makes the result usable for research.

[Try the evidence prototype](/en/#demo-evidence), inspect the [Indexa repository](https://github.com/BerryUIKI/Indexa), and read the [architecture review](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md), [citation-anchor ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md), [claim-evidence ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md), and [schema v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md).
