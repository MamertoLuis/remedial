# Design

## Context

See `proposal.md` - Why for motivation. The constraints that shape this design are:

- `docs/instructions.md` Phase 0 names six deliverables and forbids deleting or replacing functionality during discovery.
- `docs/` is already the project's durable manual location (`DEMO-USER-MANUAL.md`, `TECHNICAL-MANUAL.md`, `DESIGN.md`), and AGENTS.md requires manuals to stay in sync with behavior.
- The repo already carries 14 OpenSpec specs and one completed change, so the baseline must reconcile *claimed* behavior against *actual* behavior rather than re-describe the specs.
- The codebase is ~1,700 lines of models across four apps plus a service layer; a full static read is feasible and preferable to sampling.

## Goals / Non-Goals

**Goals:**

- Produce six evidence-backed discovery documents that map one-to-one onto the Phase 0 deliverables.
- Give every defect a stable identifier, a severity, and a citation to the instruction Part or Phase item it violates, so later changes can reference `SEC-nn` instead of re-arguing.
- Produce a change decomposition for Phases 1-5 with explicit ordering and prerequisites.
- Keep the baseline cheap to refresh: a single evidence convention and a single index.

**Non-Goals:**

- No fixes, refactors, migrations, or settings edits. Discovery only.
- No new specs and no spec deltas (see `proposal.md` - Capabilities).
- No effort estimation beyond relative ordering; no delivery dates.
- No threat model beyond what the instructions already assert as requirements.
- Not an exhaustive line-by-line audit of every template; the register focuses on security, financial integrity, and data integrity surfaces named in Part 13.

## Decisions

### D1: Discovery documents live in `docs/discovery/`, not inside the change directory

Phase 0 output is durable project reference that later phases and future maintainers read; the change directory is transient and gets archived. Keeping the six documents under `docs/discovery/` also satisfies AGENTS.md's rule that `docs/` holds project knowledge.

*Alternatives considered:* (a) everything inside `openspec/changes/phase-0-discovery/` — rejected because it disappears on archive; (b) a single `docs/DISCOVERY.md` — rejected, it would exceed a readable size and mix six different audiences.

### D2: Six documents plus one index, each owning exactly one Phase 0 deliverable

```
docs/discovery/
  README.md                 index, evidence convention, snapshot commit
  architecture-inventory.md Phase 0.1-0.3, 0.5-0.6
  functionality-inventory.md Phase 0.9
  dependency-map.md         Phase 0.4, 0.6, 0.8
  security-findings.md      Phase 0.10 (the defect register)
  data-model-assessment.md  Phase 0.3, 0.5, 0.7
  refactoring-roadmap.md    Phase 1-5 decomposition
```

*Alternative considered:* one monolithic document — rejected for navigation and review granularity.

### D3: Every claim carries an evidence citation; every document is date-stamped to a commit

Each finding states `path/to/file.py:LINE` and the commit SHA the snapshot was measured against. A finding without a citation is not admitted to the register. This is what makes the register usable in Phase 1 review and reviewable in `openspec validate` terms (no invented requirements).

*Alternatives considered:* prose-only analysis (rejected: unverifiable, rots silently); embedding code excerpts in full (rejected: duplicates source and drifts).

### D4: Four-level severity with a hard mapping to instruction Parts

`CRITICAL` = exploit without authentication or produces false financial records; `HIGH` = broken access control, audit gap, or historical-data loss; `MEDIUM` = correctness or maintainability defect with bounded blast radius; `LOW` = hygiene, documentation, or test-coverage gap. Each entry also names the Phase item that should fix it.

*Alternatives considered:* CVSS scoring (rejected: threat-model overhead with no attacker model here); ungraded prose (rejected: cannot order Phase 1).

### D5: One change per phase slice, dependency-ordered, with an explicit blocking rule

The roadmap decomposes Phases 1-5 into reviewable changes (e.g. `phase-1-security-hardening`, `payment-transaction-foundation`, `object-level-authorization-and-maker-checker`, `reporting-kpi-standardization`, `institution-configuration-and-connector-abstraction`). The blocking rule is recorded in the roadmap: no change starts before its prerequisite is archived, honoring instructions Part 15 ("Implement one approved change at a time").

*Alternative considered:* one change per instruction Part (16 changes) — rejected as too granular to sequence and review; one change total — rejected explicitly by Part 15.

### D6: The baseline is a dated snapshot with a separately maintained living register

`README.md` pins the snapshot commit. `security-findings.md` carries a `last_revalidated` field that Phase 1 updates as entries close, so the document stays useful after discovery without pretending the original snapshot is still current.

*Alternative considered:* freeze everything — rejected because Phase 1 needs a live checklist to close against.

### D7: No spec deltas, declared via `skip_specs: true`

Discovery changes no system behavior, so no requirement changes. The flag is set in `.openspec.yaml` and `openspec validate` confirms it with an INFO, not an error.

*Alternative considered:* invent a `discovery` capability — rejected as a requirement with no observable behavior, which the spec guidance forbids.

## Risks / Trade-offs

- **Baseline staleness as phases land** → `README.md` pins a commit, `last_revalidated` tracks the live register, and each Phase 1 change re-cites the entries it closes.
- **Discovery drifting into implementation** → hard boundary: no source edits in this change; any "obvious fix" is recorded as a finding plus a roadmap item, not applied.
- **False confidence from a partial read** → the evidence convention forces a citation per finding; anything not read is listed in `README.md` as an explicit coverage gap rather than implied to be clean.
- **Documentation duplication with existing manuals** → discovery documents link to `TECHNICAL-MANUAL.md` / `DESIGN.md` rather than restating architecture prose; only measured facts and defects are unique here.
- **Register used as an authorization to skip Phase 1 review** → roadmap states that every Phase 1 change still gets its own proposal and delta spec; the register is an input, not an approval.

## Migration Plan

Not applicable — no schema, data, or runtime change. Rollout is: land the six documents, run `openspec validate phase-0-discovery`, then create the first Phase 1 change from the roadmap. Rollback is deleting `docs/discovery/` and the change directory; nothing else is affected.

## Open Questions

- Whether the security register should also be emitted as machine-readable JSON for future automated gating. Deferrable: markdown tables are sufficient for Phase 1 human review.
- Whether Phase 1's change should be scaffolded in the same session Phase 0 archives, or after a review pass. Deferrable: does not change this change's tasks or the roadmap ordering.