# Phase 0 Discovery Baseline

Baseline produced for the Phase 0 discovery change (`openspec/changes/phase-0-discovery/`) required by `docs/instructions.md` Part 13.

**Baseline date:** 2026-12-02 — the value of `last_revalidated` in `security-findings.md` at creation.

**Snapshot commit:** `ada4a046d3f06047b6b37935977ee0c1ea4fabe6` (the value of `git rev-parse HEAD` at measurement). Verify with `git rev-parse HEAD` on the snapshot checkout.

**Source baseline:** `0c324a17d70784ccf31af1a546fd604751d5d76b` — the last commit that changed application source. The two commits above it (`5c4ca56`, `ada4a04`) added `docs/instructions.md` and the `.gitignore` exception that tracks this directory; no source, settings, migration, or template file differs between `0c324a1` and `ada4a04`.

**Tree state at measurement:** clean of modified or deleted tracked files. Two paths were untracked, both expected: `docs/discovery/` (this baseline) and `openspec/changes/phase-0-discovery/` (the change's artifacts).

## Documents

| Document | Covers | Phase 0 deliverable |
|---|---|---|
| [architecture-inventory.md](architecture-inventory.md) | Settings modules, apps, service layout, URL mounts, middleware, dependency footprint | 0.1, 0.2, 0.5, 0.6 |
| [data-model-assessment.md](data-model-assessment.md) | Every model, every FK `on_delete`, missing entities, constraint gaps | 0.3, 0.5, 0.7 |
| [functionality-inventory.md](functionality-inventory.md) | One entry per user-facing capability, marked Implemented / Partial / Missing | 0.9 |
| [dependency-map.md](dependency-map.md) | Import, strategy/approval/compromise, escalation/alert, reporting chains | 0.4, 0.6, 0.8 |
| [security-findings.md](security-findings.md) | `SEC-nn` defect register, severity-ranked, instruction-mapped | 0.10 |
| [refactoring-roadmap.md](refactoring-roadmap.md) | Dependency-ordered Phase 1-5 change plan with the blocking rule | Roadmap |

**Blocking rule:** no change in the [roadmap](refactoring-roadmap.md#blocking-rule) starts until every change it depends on has been archived, and every change still carries its own proposal and delta specs. The roadmap is an input to each change, not an approval of it.

## Evidence convention

Every factual claim in these documents carries a citation in the form `path/to/file.py:LINE`. Use the full path on a document's first mention of a file, or wherever the bare filename would be ambiguous; later citations in the same document may shorten it to `file.py:LINE`. A bare `:LINE` continues the file named immediately before it. Findings in the register additionally carry:

- a stable id (`SEC-nn`) that later changes cite instead of re-arguing;
- a severity from the legend in `security-findings.md`;
- the `docs/instructions.md` Part or Phase item the defect violates;
- the roadmap change that is expected to close it.

A claim without a citation is a coverage gap, not a finding. Line numbers refer to the snapshot commit above; after large refactors, re-locate by symbol name (`grep -n "def name"`), not by line.

## Areas not inspected

The register is deliberately scoped to the security, financial-integrity, and data-integrity surfaces named in `docs/instructions.md` Part 13. The following were **not** audited and must not be read as clean:

- Templates under `**/templates/` beyond the auth/role controls referenced by `core-data-edit-access`; no template-level output-encoding review was performed.
- JavaScript in `**/static/`; no client-side review.
- Migration files beyond confirming they are versioned and that no destructive migration is pending.
- `account_master/services/demo_seed.py` business rules beyond its role in seeding; demo-only behavior is out of scope for production readiness.
- The live iAccs connection path (`services/iaccs/connection.py`) against a real database; tests skip unless `IACCS_LIVE=1`.
- Every test assertion; only the presence and naming of suites was reviewed, plus the gating suite's outcomes.
- Performance characteristics under production data volume.

## Maintenance

This baseline is a dated snapshot with one living part: the `last_revalidated` field in `security-findings.md`, which Phase 1 updates as entries close. All other documents are frozen at the snapshot; corrections belong in a new discovery pass, not silent edits.

## Snapshot

Measured at `ada4a046d3f06047b6b37935977ee0c1ea4fabe6`; application source identical to `0c324a17d70784ccf31af1a546fd604751d5d76b`.