# Global Engineering Mandates (SDD v2.3.0 Observable)

These instructions are fundamental and must be followed by all agents operating in this Hub. They prioritize logic-first governance, deterministic SDD workflows, and centralized project memory.

## 🔒 0. SESSION BOOTSTRAP (EXECUTE BEFORE ANY RESPONSE)
Before responding to the user, the agent **MUST** perform this mental and operational checklist:
0. **Mode Check**: Verify `.hub-mode` and apply `token-distiller` guidelines.
1. **Rehydrate Context**: Read `openspec/config.yaml` (project context and per-artifact rules), then `openspec/specs/` (the durable capabilities) and `openspec/changes/` (work in flight).
2. **Context Budget Check**: Target active tokens under 40k. If over 60k, actively trigger context optimization.
3. **Onboarding Alignment**: Consult `docs/instructions.md` and the skills in `.pi/skills/` to align with the project culture.
4. **Task Sizing**: Classify task complexity (Quick, Small, Medium, Large, Complex) according to the SDD table.
5. **Skill Matching**: Consult the **Skill Router** below to select the appropriate tools.
6. **SDD Verification**: If it is a development task, validate that the change directory under `openspec/changes/<change>/` carries `proposal.md`, `design.md`, `tasks.md`, and its `specs/` deltas.

## 📍 SKILL ROUTER
Use this guide to identify the mandatory skill for each context:

| If the task involves... | USE this skill |
|-------------------------|----------------|
| Specification & Planning | `sdd` (`orchestrator`, `planner`) |
| Python & Environment | `python-patterns` (Decision Matrix) + `python-uv` (includes Django/Async expert domains) + `django-expert` + `fastai-expert`|
| Architecture & ADRs | `architecture` |
| Quality & Clean Code | `clean-code-mentor` |
| Knowledge Management | `skill-factory`|
| Mobile (Flutter) | `flutter-fvm` |
| Observability & SRE | `observability-expert` |
| Git & Versioning | `git-workflow` |
| Token Management | `token-distiller` |

> [!TIP]
> **Skill Chain Loading**: Skills are often interdependent. For example, `python-patterns` should always be followed by `python-uv` and a domain expert like `django-expert` to ensure architectural alignment from decision to implementation.

## 1. SDD Framework (Mandatory for Development)
Any construction, development, or significant refactoring task **MUST** utilize the **SDD (Spec-Driven Development)** framework.
- **Phase 0: ALIGN (Relentless Grilling)**: Before specifying, the agent MUST challenge plans relentlessly against the domain model (Grilling Session) and align precise domain terminology inside `CONTEXT.md` (Glossary).
- **Workflow & Persistence**: Upon technically completing a task, the agent **MUST** proactively perform SDD Phase 4 (Review & Persistence).
- **Artifact Ownership**: All technical specifications, plans, and task lists must reside in `openspec/changes/<change>/`.
- **State Synchronization**: Keep `openspec/changes/<change>/tasks.md` truthful at every milestone, and keep the manuals in `docs/` matching the delivered behaviour.

## 2. Architectural Integrity
- **Architecture-First**: Critical decisions must be recorded as a decision entry in the change's `openspec/changes/<change>/design.md`, which is this project's ADR.
- **Diagram-as-Code**: All technical drawings and flows must use **Mermaid** syntax integrated into Markdown.
- **Logic-First**: Avoid hidden logic or CLI dependencies for governance; all rules must be visible in Markdown.

## 3. Quality Standards (Clean Code)
- Strictly follow **SOLID, YAGNI, DRY, and KISS**.
- Prioritize simplicity and maintainability; avoid over-engineering.
- **Document Purity Principle (Anti-Fragmentation)**: Avoid fragmenting operational instructions or specs. Unified references (such as `handoff-protocol.md` and `operational-guidelines.md`) must be favored to minimize LLM token bloat and cognitive friction.
- All code must pass verification (manual audit or automated tests).

## 4. Knowledge Management
- **Local Knowledge Graph (LKG)**: Every new feature or significant architectural change **MUST** be updated in the Central Knowledge Map (see below).
- **Relationship Mapping**: Before major refactors, analyze the impact on existing entities and relationships using the knowledge map.

### 🗺️ Central Knowledge Map (Ecosystem)
```mermaid
graph TD
    subgraph Core ["Core Workflow"]
        SDD[sdd] --> BR[brainstorming]
        SDD --> ARCH[architecture]
        SDD --> GIT[git-workflow]
    end

    subgraph Quality ["Quality & Governance"]
        CCM[clean-code-mentor]
        OBS[observability-expert]
        GIT --> SDD
    end

    subgraph Domain ["Expert Domains"]
        SDD --> DJ[django-expert]
        SDD --> FA[fastapi-expert]
        SDD --> FL[flutter-fvm]
    end

    subgraph Operational ["Operational Support"]
        TD[token-distiller]
        UV[python-uv]
        YT[youtube-transcript]
    end

    %% Relationships
    ARCH --> CCM
    FA --> UV
    DJ --> UV
    BR --> ARCH
    CCM --> OBS
    GIT --> CCM
```

## 5. Mandatory Skill Usage
- **Skill-Driven Execution**: Identifying and using the most appropriate skill for each task is mandatory. Executing technical activities without the support of a specific skill's instructions is prohibited.

## 6. Version Control & Git
Every agent **MUST** strictly follow the project's versioning standards, recorded in `.agents/skills/git-workflow/SKILL.md` and mirrored into the canonical skill set at `.pi/skills/`. `.agents/` and `.pi/` are generated mirrors: edit the root only.
- **English-Only Commits**: All commit messages must be written in **English**.
- **Conventional Commits**: Use the standard format (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`).
- **Atomic Commits**: Commits must be atomic and, whenever possible, reference task IDs from `tasks.md`.
- **History Integrity**: Use `rebase` to maintain a linear history before merging into `main`.
- **Isolated Execution (Worktree)**: For **Medium+** tasks or when working on parallel features, agents **MUST** use `git worktree` to maintain isolated environments and prevent context contamination between branches.
- **Documentation Sync**: Every feature/task commit that changes externally visible behavior MUST keep the manuals in `docs/` in sync — update `DEMO-USER-MANUAL.md` and `TECHNICAL-MANUAL.md` (and `DESIGN.md` when architecture changes) either in the same commit or as an immediately following `docs:` commit. Manuals MUST never drift from the implemented behavior. Similarly, README changes are documented in the README, not duplicated in the manuals.


## 🔒 7. SESSION EXIT GATE (EXECUTE BEFORE ENDING)
Before ending the session or delivering the task, the agent **MUST** validate:
1. **Validation**: Check if all Acceptance Criteria (ACs) from `spec.md` were met.
2. **Tasks Update**: Does `tasks.md` reflect the real state of implementation?
3. **State Sync**: Does `openspec/changes/<change>/tasks.md` carry the current progress and next steps?
4. **Learnings Capture**: Record new patterns or fixed bugs where they belong: the change's `design.md` for a decision, `docs/TECHNICAL-MANUAL.md` for a rule, the relevant `openspec/specs/` capability for behaviour.
5. **Docs Update**: Update the `docs/` documents as needed, or after every feature commit — manuals MUST reflect the delivered behavior (new screens, commands, workflows, or removal of old ones).
6. **Audit Pass**: Execute `make audit` and ensure "100% COMPLIANT" status. Failures MUST be fixed before session delivery.
7. **Knowledge Update**: Refresh the Central Knowledge Map (embedded in Section 4) if the project structure or skill relationships changed.

## 8. Single Source of Truth (Root First)
The root directory is the ONLY allowed location for editing instructions and skills.
- **Root-Only Edits**: Agents MUST NEVER edit `.agents/`, `.agent/`, `.claude/`, or `.gemini/` folders directly.
- **Conflict Resolution**: If a divergence is detected, the root version always prevails. Any improvement found in runtime folders must be backported to the root.
- **Mandates Governance**: Any change to global mandates must be made in this file at the root, then propagated by the spec-sync workflow (the `openspec` archive/sync step that writes the change's deltas into `openspec/specs/`). There is no `make sync` target.

## 9. Observable Governance (Gated Workflow)
Every action must be traceable and permission-gated by the SDD state machine:
- **State Machine Integrity**: You MUST NOT move a change past its current phase until every task in `openspec/changes/<change>/tasks.md` is marked `[x]`. A task CANNOT be marked as completed unless there is verifiable evidence (commit hashes or logs) that the application builds successfully, passes the linting, and passes all tests.
- **Metadata Mandate**: Every Markdown artifact created or modified MUST end with the `<!-- @sdd-state -->` block.
- **Initial State Policy**: All new feature artifacts must be initialized with `status: IN_PROGRESS`. Only freeze to `status: COMPLETED` when transitioning between handoff points.
- **Prohibited**: Never jump to `VERIFY` phase without completing the `IMPLEMENT` cycle.

---

<!-- @sdd-state -->
```yaml
version: "2.3.0"
feature_id: "GLOBAL-MANDATES-EVOLUTION"
phase: "IMPLEMENT"
status: "COMPLETED"
last_update: "2026-11-28T08:52:00Z"
evidence_checksum: "ffb546e"
```
