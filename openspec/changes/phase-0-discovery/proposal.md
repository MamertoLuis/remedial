# Proposal

## Why

`docs/instructions.md` mandates a Phase 0 discovery baseline before any refactoring, yet the repository has none. Fourteen OpenSpec specs and one completed change cover parts of Phases 1-5, but nothing records the current architecture, the inventory of working functionality, the dependency map, or a severity-ranked defect register. Without that baseline, phase sequencing, change decomposition, and blast-radius analysis are guesswork, and the most dangerous defects in the codebase stay undocumented.

The defects are not hypothetical. A CSRF-exempt endpoint (`mark_installment_paid`) fabricates payment records on any `HX-Request`, several banking-data views have no authentication decorator, Django debug routes and the debug-toolbar middleware are wired into production settings, historical records are `CASCADE`-deleted, and no payment-transaction model exists at all. Each of these contradicts a specific numbered instruction, but today they are scattered across the code rather than captured in one auditable place.

## What Changes

- Add a Phase 0 discovery baseline made of six deliverables: architecture inventory, existing-functionality inventory, dependency map, security findings register, data model assessment, and refactoring roadmap.
- Record current behavior as it actually is, not as the specs claim it is, so later changes can cite evidence rather than assumptions.
- Publish a severity-ranked defect register keyed to the Parts and Phase items of `docs/instructions.md`, which becomes the mandated input to Phase 1.
- Publish a change decomposition for Phases 1-5 with explicit dependency ordering and per-change prerequisites.
- **No runtime behavior changes.** No source, model, migration, settings, template, or OpenSpec spec edits are made by this change.
- **BREAKING**: none.

## Capabilities

### New Capabilities

None. This change is documentation and analysis only: it produces discovery documents under `docs/discovery/` and no system behavior. Per the spec guidance, a change with no spec-level behavior must set `skip_specs: true` in its `.openspec.yaml` rather than invent a requirement to satisfy validation. The `.openspec.yaml` for this change sets that flag.

### Modified Capabilities

None. No existing capability's requirements change. The specs that describe behavior contradicted by the code (for example `core-data-edit-access` claiming only system administrators edit core-mirrored records while `account_list` and several write views remain unauthenticated) are recorded as findings in the security register. Fixing them is the work of later changes, each of which will carry its own delta spec.

## Impact

- **Artifacts added**: `docs/discovery/` (architecture inventory, functionality inventory, dependency map, security findings, data model assessment, refactoring roadmap).
- **Code, schema, migrations, settings, templates**: untouched.
- **OpenSpec specs**: untouched; no deltas and no sync required.
- **Systems**: none at runtime. The only downstream effect is that Phases 1-5 gain an evidence-based baseline and an ordered change plan.
- **Risks**: the baseline can go stale quickly. Mitigation is to date-stamp every document with the commit it was measured against and to treat the register as living until Phase 1 closes.