---
title: 'Why finding an image is easier than finding the attempt again'
slug: 'omera-local-image-workflow'
date: 2026-12-18
lang: 'en'
translation: 'omera-local-image-workflow'
demo: 'collection'
description: 'What Omera’s local-first image archive teaches about preserving prompts, grouping attempts, and building toward a creative workspace.'
---

Generative image tools make producing an image easy. They make something else harder: returning to a set of attempts three weeks later, remembering which prompt and seed produced it, comparing variations, and keeping the one that worked. Omera is my answer to that problem. It is a local asset manager and prompt studio for AI-generated images, and version 1.0.0 shipped on 2026-12-13.

Omera began from a simple observation: the useful information is often already inside the file. A generated PNG can carry the positive and negative prompt, model, sampler, steps, CFG, seed, dimensions and sometimes the full workflow graph. If the archive reads that metadata first, it does not need to guess from filenames or thumbnails.

## Architecture: the gallery reads from an index, not a folder crawl

```text
Vue 3 Studio UI (grid / table / inspector)
                  |
            Tauri IPC shell
                  |
  domain | metadata | scan | storage
  tagger (WD14 ONNX) + clip (CLIP / SigLIP ONNX)
        |                    |
   SQLite WAL          local files / thumbnails
```

Omera is built on Tauri 2, Rust, Vue 3, TypeScript and SQLite. The Tauri shell stays thin: validate input, take the narrow state needed, call a Rust crate and return a value. Heavy scanning, metadata parsing, thumbnail work and optional ONNX inference live in the Rust workspace. SQLite runs in WAL mode so browsing can continue while background scans reconcile new files.

The architecture makes gallery usability a storage and rendering problem. The interface renders from the indexed database before any filesystem reconciliation begins. Keyset pagination, per-column binary search for waterfall visibility, frame-coalesced scrolling and demand-driven thumbnails keep work near the visible viewport instead of scanning the entire library on every scroll.

Omera’s published benchmark for a warm database reports 143.55 ms to a usable 50,000-image gallery and zero main-thread long tasks during a rapid scrollbar drag. Those are implementation measurements, not a universal promise; the important design choice is that the gallery does not block on a full filesystem pass before it becomes useful.

## Three tradeoffs behind the local archive

**Metadata comes from the file, but formats are not universal.** Omera recovers prompts and parameters from WebUI, ComfyUI, NovelAI, Fooocus, InvokeAI and other formats, and can rebuild a workflow when a card is dragged back to ComfyUI or WebUI. This preserves the path between an output and the settings that produced it. The cost is a parser surface that must follow generator changes, and support means file-format interoperability rather than affiliation with those tools.

**Filtering is not grouping.** Filtering narrows a collection while leaving every item in place. Grouping requires a persistent decision about which outputs belong to one attempt. Omera’s burst stacking uses normalized prompt similarity, model context and a generation time window to suggest groups, then lets a person expand a stack, choose its cover, compare members or flatten it again. The decision is deliberately reversible because automatic grouping can be wrong.

**Zero-copy access and managed storage solve different needs.** An External Link folder is indexed where it lives, with no file copying. A managed vault gives Omera control over ingestion and cleanup. An AIGC pipeline folder watches generator output, waits for files to finish writing and harvests new results. Linked folders reduce duplication and preserve existing workflows, while managed storage can provide stronger cleanup and recovery controls. Treating every library as one mode would force a bad compromise.

## What 1.0 does not solve yet

Omera 1.0 is a real local archive, but its boundaries are documented:

- Reference-to-generation was deferred past 1.0.0. Omera can capture, organize and return prompts and workflows, but turning a kept reference into the next generation is still post-1.0 work.
- Remote media mirroring is upload-only. Remote-to-local pull, ETag delta reconciliation and bidirectional sync remain planned.
- Color-palette indexing, the LAN web companion and further faceted analytics are on the post-1.0 roadmap.
- The runtime is SQLite. Historical MySQL and PostgreSQL checklists describe prototype work, not an end-to-end remote backend available today.
- The motion facet still needs real-media validation before that milestone can be considered closed on evidence.

The archive is therefore good at preserving context and helping a person return to a set of attempts. It does not yet claim to close the full generate → review → reuse loop.

## From Omera toward a selection-based workspace

Working on Omera clarified a second problem: if the collection is organized, how should the next creative action work? A separate project explores that question through a selection-based canvas over local engines such as ComfyUI and WebUI, or user-supplied cloud APIs, without exposing node wiring as the primary interface.

Its architecture describes five execution port types, high-level actions, versioned projects, immutable task records, deterministic cache keys, isolated managed runtimes and a local loopback service. Those are implementation specifications. The repository explicitly says that live release acceptance is not complete: real engine inference, authorized cloud journeys and clean-machine installation still require verification.

The connection between the two projects is conceptual, not a claim that they are already one product. Omera preserves the evidence of past attempts. The adjacent exploration investigates how to reduce the cost of the next attempt while keeping execution state, assets and failure modes visible.

## Design lesson

The basic unit of a creative archive is not a file. It is an attempt with context: a prompt, a model, a seed, parameters, variations and a human judgment about what to keep. A local-first tool should preserve that context, make grouping reversible and keep export paths open. Only then can a collection become a useful part of the creative process.

[Try the collection prototype](/en/#demo-collection), inspect the [Omera repository](https://github.com/BerryUIKI/Omera), and read the [architecture](https://github.com/BerryUIKI/Omera/blob/main/docs/ARCHITECTURE.md), [ingestion and stacking design](https://github.com/BerryUIKI/Omera/blob/main/docs/INGESTION_AND_STACKING.md), and [performance notes](https://github.com/BerryUIKI/Omera/blob/main/docs/PERFORMANCE.md). For the adjacent creative-workspace exploration, see this [public repository](https://github.com/BerryUIKI/AI-Studio) and its [product vision](https://github.com/BerryUIKI/AI-Studio/blob/main/docs/PRODUCT_VISION.md).
