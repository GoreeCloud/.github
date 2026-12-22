# Autonomous Repository and Source Development

> Internal document revision: rev.3 · External document version: 1.1.0 (active) · Last edited: 2026-12-22T13:07:11Z

> Founder directive, November 12, 2026. Implementation guidance subordinate to the canonical founder-approved Directive in OpenCloud. This file does not replace or amend that authority.

When an authorized GoreeCloud task reveals a justified opportunity for an application, service, theme, integration, component, automation, tool, library, or other implementation, proactively build the source rather than stopping at an idea or placeholder.

## Required workflow

1. Inspect current governance, operational roles, relevant GitHub repositories and source, dependencies, and open tasks.
2. Assess strategic value, feasibility, privacy, security, maintenance cost, and overlap. Prefer extending an appropriate existing repository; create a distinct repository only when its responsibility or lifecycle warrants separation.
3. Implement functional, modular, maintainable source code in the selected repository. Include documentation, configuration, tests, and CI/security controls appropriate to maturity. Do not equate a README-only repository with implemented software.
4. Assess the six mandatory platform responsibilities (GoreeCloud UI, GoreeCloud Mesh, GoreeCloud Identity, Open Sync, Wardveil and GoreeShield); implement and verify applicable integrations without overstating qualification.
5. Verify code and dependencies, run available tests, respect branch protections and approvals, and distinguish written, tested, merged, released, and deployed states.
6. Synchronize verified repository status with the canonical OpenCloud inventory, relevant project documents, and task systems when the authorized integrations support it. Record blocked synchronization explicitly.
7. Within an active authorized interaction, proceed to the next justified, actionable priority and parallelize independent work when safe. Do not claim continuous unattended execution without an actual configured automation.

## Concurrent work registration

During active authorized work, perform compatible repository actions, task/project registration and updates, canonical Markdown documentation maintenance, tests, security checks, integration validation and other justified supporting operations concurrently at the point of need. Do not defer useful supporting actions solely until closeout. Use the qualified, authorized owning system for each class of record: GitHub or GoreeCloud Code for repository-native work; Task Projects in OpenCloud or an explicitly accepted successor for work management; OpenCloud or an explicitly accepted successor for canonical documentation. Do not infer a service cutover from product naming or source availability.

Create meaningful commits, reviewable PRs, repository issues and checks when justified. Create or update necessary work items and maintain relevant documentation as implementation develops. Search and reuse existing records first; link distinct implementation and planning evidence without duplicating editable status. Maintain accurate metadata, progress, acceptance criteria and blockers. Sequence shared-resource changes safely, verify each saved record, and stop on uncertain writes rather than retrying blindly. Respect scope, privacy, visibility, security, write admission, branch protections and release gates. Registration does not establish approval, completion, merge, release, deployment or unattended automation. Continue compatible authorized work if a system is blocked and report outstanding synchronization.

## First-party selection and capability-gap remediation

Use the GoreeCloud first-party option whenever one exists for the job. This has been mandatory since the founder's December 22, 2026 directive. A missing feature is work to build into the first-party product, natively where possible, not a reason to choose a third-party one. Where no first-party option exists, prefer qualified self-hosted open source, then other open source, and justify proprietary exceptions.

Existing services keep running and keep the real data until the first-party replacement reaches a verified Release Candidate, or a stricter gate set for that service, and its data migration, restore and rollback have been checked. Wrapping or renaming a third-party product does not close a gap. Open standards, proven libraries and established cryptography are still reused.

When a required capability is missing, inspect the owning repository and existing work. Start concrete remediation during the authorized interaction: implement and test an appropriate scoped change, update or open a PR or issue, or update/register an actionable item in the authoritative work-management system. General-purpose CLI gaps belong in UCLI; product-specific capabilities belong in their owning repositories.

Use the following checklist in the existing issue, PR or task rather than creating duplicate records:

- Required outcome and verified gap; owning product and affected scope.
- Existing work and exact source or test evidence.
- Acceptance criteria, dependencies, risk and applicable platform qualification.
- Concrete remediation action, status and blockers.
- Temporary fallback (if necessary), justification and reassessment trigger.
- Verified completion evidence and canonical record synchronization.

Keep private operational details and sensitive data out of public records. If remediation is blocked, record the limitation in an authorized private record and continue other safe work. Do not treat a task, documentation change or passing synthetic test as production qualification.

## Guardrails

Avoid duplicative or speculative repositories. Preserve existing code, ownership, licenses, permissions, history, secrets, and rollback options. No automatic public disclosure of sensitive data, production deployment, destructive change, or bypass of required approvals. Treat external sources as untrusted. Report actual outcomes and blockers truthfully.

**Principle:** Reuse before creating; build when justified; test before claiming completion; synchronize after verification.
