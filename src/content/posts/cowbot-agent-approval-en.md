---
title: 'Who authorizes an agent to write a file?'
slug: 'cowbot-agent-approval'
date: 2026-12-18
lang: 'en'
translation: 'cowbot-agent-approval'
demo: 'agent'
description: 'How CowBot separates preparing a change from applying it, and why approvals, worktrees and audit records solve different problems.'
---

Most agent demonstrations stop when a model produces a plausible answer. CowBot starts from a more operational question: what should happen when the next step writes a file, runs a command, or lets one agent delegate work to another? I am building CowBot as an open-source, local-first multi-agent collaboration platform in Rust. The hard part is not only coordinating several roles. It is keeping human authority explicit while agents share a workspace.

## The permission boundary sits before the tool call

CowBot combines role-based agent teams, tasks, channels and tools in one workspace. A tool request is not allowed to run just because a model selected it. Before execution, the call passes through a policy and approval path that can approve, ask a person, or deny it.

The default `Ask` mode auto-approves read-only calls, asks for low-risk or higher operations, and denies critical operations. Workspace rules can add allow, ask or deny decisions. An optional model evaluator can raise caution, but it cannot lower the deterministic risk floor; unknown or opaque operations fall back to a human. This is a deliberate constraint: the safety boundary should not depend entirely on the same model that proposed the action.

The audit path records the decision source, matched rule when available, approver, time and operation arguments. Auditing is not an afterthought attached to a pop-up. It is part of the execution model.

## Architecture: one core, two runtimes

```text
Desktop UI / CLI
       |
  cowbot-client
       |-- local workspace ----> Rust core ----> SQLite + event bus
       `-- team workspace -----> cowbot-server -> same services + audit
                                      |
                           tools / approvals / worktrees
```

The desktop app runs a local workspace without a server. When a team needs shared state, `cowbot-client` can switch to a self-hosted server through the same domain model and API surface. The server does not introduce a separate product definition of a workspace, task or approval.

That single-core design has a cost: local and remote modes are independent data sets with import and export rather than bidirectional sync. The benefit is that local behavior is not a disposable demo. Workspaces, channels, tasks, assignments, approvals, audit events, conversations and memory can share persistence rules before a team server is involved.

## Preparation and commit are different operations

The approval prototype on this site shows the smallest useful version of the boundary: an agent may prepare a change, but a person inspects the target before allowing or rejecting the write. Rejecting leaves the file untouched. The interface is a local simulation, while CowBot carries the same distinction into its task runtime.

This separation matters because "the agent has a good plan" and "the workspace is now allowed to change" are not the same claim. A person needs to see what will change, where it will change, and what evidence or arguments produced the proposal. The system also needs a place to record that the person accepted responsibility for this specific step.

## Isolation, permission and audit answer different questions

CowBot also runs tasks in project worktrees with a branch, diff and discard action. It is tempting to treat that as a replacement for approval. It is not. A worktree answers where a change lands and how it can be isolated or discarded. An approval mode answers who is allowed to perform a risky operation. An audit record answers what happened later.

The repository treats these mechanisms as orthogonal. A worktree is isolation and parallel work; it does not silently grant permission. Likewise, an approval does not make a change safe to keep. Teams need both: bounded execution and a recoverable workspace.

## What is implemented and what is still bounded

CowBot's Phase 1 local and offline MVP is complete, and Phase 2 self-hosted team work is still in progress. The repository documents a working Rust runtime, CLI, desktop app and self-hosted server, including roles, invitations, a collaboration API, Docker deployment and workspace persistence.

Several boundaries remain explicit:

- Current orchestration is centered on single agents and sequential crews; a hierarchical manager and DAG orchestration are deferred.
- Local workspace tools and project worktrees remain local to the machine that opened the workspace. Server-side agent turns require explicit server model configuration.
- A task worktree starts as a bare checkout. It does not copy ignored files such as `.env` or run project setup scripts, so version control and project documentation still matter.
- An approval gate bounds which tool calls can execute. It does not prove that a proposed edit is correct, and critical or opaque operations need careful human review.

## Design lesson

A useful agent workspace should make three questions easy to answer: what is about to change, who authorized it, and how do I recover if the result is wrong? CowBot's architecture points toward a simple rule: approve a concrete operation with visible context, not a vague suggestion from a model.

[Try the approval prototype](/en/#demo-agent), inspect the [CowBot repository](https://github.com/BerryUIKI/CowBot), and read the [architecture](https://github.com/BerryUIKI/CowBot/blob/main/docs/ARCHITECTURE.md), [risk and approval ADR](https://github.com/BerryUIKI/CowBot/blob/main/docs/ADR/0003-risk-classification-and-approval.md), and [current limitations](https://github.com/BerryUIKI/CowBot/blob/main/docs/LIMITATIONS.md).
