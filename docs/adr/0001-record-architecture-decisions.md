# 0001 — Record architecture decisions

- Status: Accepted
- Date: 2026-12-01

## Context

This repository needs a durable record of decisions that are expensive to
reverse: data ownership, public interfaces, module seams, auth, money, and
anything a future agent could misread from the code alone.

## Decision

We record architecture decisions as ADRs in `docs/adr/`. Each ADR states the
context, the decision, and the consequences. Superseded decisions are marked,
not deleted.

## Consequences

- Future work reads the ADRs before changing a seam.
- A review can cite an ADR instead of re-litigating the same trade-off.
- Agents get context that is not obvious from the current code.
