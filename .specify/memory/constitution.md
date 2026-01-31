<!--
SYNC IMPACT REPORT
==================
Version change: 0.0.0 → 1.0.0 (initial constitution)
Modified principles: N/A (first version)
Added sections:
  - Core Principles (3 principles)
  - Development Workflow
  - Quality Gates
  - Governance
Removed sections: None
Templates requiring updates:
  - .specify/templates/plan-template.md: ✅ compatible (Constitution Check section exists)
  - .specify/templates/spec-template.md: ✅ compatible (requirements and testing sections align)
  - .specify/templates/tasks-template.md: ✅ compatible (phase structure supports principles)
  - .specify/templates/checklist-template.md: ✅ compatible
Follow-up TODOs: None
-->

# Music Analysis Constitution

## Core Principles

### I. Quality First

All code MUST meet quality standards before integration:

- **Test-Driven Development**: Tests MUST be written before implementation code. The Red-Green-Refactor cycle is mandatory for all new functionality.
- **Code Review**: All changes MUST be reviewed before merging. Reviews verify correctness, readability, and adherence to this constitution.
- **Documentation**: Public APIs and complex logic MUST be documented. Documentation lives alongside code, not in separate locations.

**Rationale**: Quality issues compound over time. Catching defects early through testing and review is orders of magnitude cheaper than fixing them in production.

### II. Modular Architecture

The codebase MUST maintain clear boundaries and separation of concerns:

- **Single Responsibility**: Each module, class, or function MUST have one clear purpose. If a component does multiple things, split it.
- **Explicit Dependencies**: Dependencies MUST be explicit and injected, not hidden or global. This enables testing and substitution.
- **Clean Interfaces**: Modules communicate through well-defined interfaces. Implementation details MUST NOT leak across boundaries.

**Rationale**: Modular code is easier to understand, test, modify, and reuse. Tight coupling creates fragile systems where changes cascade unpredictably.

### III. Simplicity

Favor simple, straightforward solutions:

- **YAGNI (You Aren't Gonna Need It)**: Do NOT build features or abstractions for hypothetical future needs. Solve today's problem today.
- **Minimal Dependencies**: Every external dependency is a liability. Add dependencies only when they provide clear, substantial value.
- **Readable Over Clever**: Code is read far more often than written. Prefer obvious implementations over clever optimizations unless performance requires otherwise.

**Rationale**: Complexity is the primary enemy of software maintainability. Simple systems are easier to debug, extend, and operate.

## Development Workflow

All feature development follows this process:

1. **Specification**: Define requirements and acceptance criteria in spec.md
2. **Planning**: Create implementation plan with technical decisions in plan.md
3. **Task Breakdown**: Generate ordered tasks in tasks.md
4. **Implementation**: Execute tasks following TDD practices
5. **Review**: Verify changes meet specification and constitution

Changes that skip steps MUST be justified and documented.

## Quality Gates

Before merging, all changes MUST pass:

- [ ] All existing tests pass
- [ ] New functionality has corresponding tests
- [ ] Code follows project style and conventions
- [ ] No new warnings or linting errors
- [ ] Documentation updated for API changes
- [ ] Constitution principles verified

## Governance

This constitution supersedes all other development practices in this repository.

**Amendment Process**:
1. Propose changes with rationale
2. Review impact on existing code and workflows
3. Update constitution version and changelog
4. Communicate changes to all contributors

**Versioning Policy**:
- MAJOR: Principle removal or incompatible redefinition
- MINOR: New principle or significant expansion
- PATCH: Clarifications and non-semantic changes

**Compliance**: All pull requests and code reviews MUST verify adherence to these principles. Deviations require explicit justification in the PR description.

**Version**: 1.0.0 | **Ratified**: 2025-01-28 | **Last Amended**: 2025-01-28
