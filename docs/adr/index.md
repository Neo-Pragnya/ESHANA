---
title: "Architecture decision records"
description: "The twelve ADRs from the master plan, their current status and what each decided."
---

# Architecture decision records

| ADR | Decision | Status |
|---|---|---|
| [001](001-ephemeris-provider-and-licensing.md) | Ephemeris provider and licensing | Accepted; Swiss adapter decided by ADR-011 (separate AGPL package) |
| [002](002-time-representation.md) | Time representation | Accepted |
| [003](003-house-systems.md) | House system handling | Accepted |
| [004](004-rule-packaging.md) | Rule packaging | Accepted; YAML packs decided by ADR-012 |
| [005](005-ontology-persistence.md) | Ontology persistence | Accepted |
| [006](006-api-shape.md) | API shape | Accepted |
| [007](007-naming-and-scope.md) | Naming and scope | Accepted; clearance closed by ADR-011 |
| [008](008-licensing-model.md) | Licensing model | Accepted |
| [009](009-human-design-rights.md) | Human Design nomenclature and mapping rights | Closed by ADR-011 (open source, no commercial launch) |
| [010](010-privacy-and-retention.md) | Privacy and data retention | Accepted |
| [011](011-open-source-distribution.md) | Open-source distribution as libraries | Accepted (2026-11-20) |
| [012](012-yaml-rule-packs.md) | Data-driven rule packs are YAML | Accepted (2026-11-21) |
| [013](013-local-engine-adapter.md) | The studio's engine adapter is the engine compiled to WebAssembly | Accepted (2026-11-23) |
| [014](014-javascript-binding.md) | One WebAssembly package for browsers and Node | Accepted (2026-11-24) |
| [015](015-study-notes-as-content-packs.md) | The author's study notes ship as attributed content packs | Proposed (implemented in 0.5.10; awaits the owner's confirmation) |

Format: context, decision, consequences, status. An ADR is amended by a new ADR, not edited in place, once accepted.
