<div align="center">

**🌐 Choose Language / Selecione o Idioma / Elija el Idioma**

[![🇺🇸 English](https://img.shields.io/badge/🇺🇸%20English-README.md-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇧🇷 Português](https://img.shields.io/badge/🇧🇷%20Português-README__PT.md-009C3B?style=for-the-badge)](README_PT.md)&nbsp;&nbsp;&nbsp;[![🇪🇸 Español](https://img.shields.io/badge/🇪🇸%20Español-README__ES.md-C60B1E?style=for-the-badge)](README_ES.md)

</div>

---

<div align="center">

[![🇺🇸 English](https://img.shields.io/badge/🇺🇸%20English-Current-005CA5?style=for-the-badge)](README.md)&nbsp;&nbsp;&nbsp;[![🇧🇷 Português](https://img.shields.io/badge/🇧🇷%20Português-README__PT.md-009C3B?style=for-the-badge)](README_PT.md)&nbsp;&nbsp;&nbsp;[![🇪🇸 Español](https://img.shields.io/badge/🇪🇸%20Español-README__ES.md-C60B1E?style=for-the-badge)](README_ES.md)

```text
████████████████████████████████████████
██ DATA GOVERNANCE & PRIVACY PLATFORM ██
████████████████████████████████████████
```

**Data Governance & Privacy Platform**

Local workflows for synthetic data inventory, quality, and privacy operations.

---

<br/>

> **A local operations workspace for accountable data stewardship.**
> Catalog assets, review quality, and preserve evidence for human decisions.

<br/>

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](#technology-stack) [![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](#data-model) [![Dependencies](https://img.shields.io/badge/runtime_dependencies-0-2E7D32?style=for-the-badge)](#technology-stack) [![Tests](https://img.shields.io/badge/tests-146-6A1B9A?style=for-the-badge)](#automated-tests) [![Connector mode](https://img.shields.io/badge/connectors-simulated-BF360C?style=for-the-badge)](#system-modules) [![API](https://img.shields.io/badge/API-loopback_only-1565C0?style=for-the-badge)](#security)

![Primary package](https://img.shields.io/badge/packages-2-005CA5?style=flat-square) ![Audit files](https://img.shields.io/badge/audit_files-43-6A1B9A?style=flat-square) ![Files meeting 101 lines](https://img.shields.io/badge/files_%E2%89%A5101_lines-37-BF360C?style=flat-square) ![Scale target](https://img.shields.io/badge/scale_target-1001_not_met-C62828?style=flat-square) ![Connectors](https://img.shields.io/badge/simulated_connectors-2-2E7D32?style=flat-square)

</div>

---

## 📑 Table of Contents

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

| Left column | Right column |
|---|---|
| **🏗️ System** | **💼 Business** |
|---|---|
| [Overview](#overview) · [Architecture](#system-architecture) · [Technology Stack](#technology-stack) · [Project Structure](#project-structure) | [Business Rules](#business-rules) · [Functional Requirements](#functional-requirements) · [Non-Functional Requirements](#non-functional-requirements) |
| **📦 Modules**<br/>[System Modules](#system-modules) · [Data Model](#data-model) · [System Flows](#system-flows) | **📐 Design**<br/>[Design Patterns Applied](#design-patterns-applied) · [Automated Tests](#automated-tests) · [Metrics & Monitoring](#metrics-monitoring) |
|  | **🔐 Security & Ops**<br/>[Security](#security) · [Installation & Execution](#installation-execution) · [Known Limitations](#known-limitations) |

---

</details>

## 🌟 Overview

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

This project is a local-first operational workspace for cataloging synthetic data assets, reviewing quality, and handling privacy work items. The browser interface uses a small Python HTTP API, while SQLite persists tenant-scoped metadata and audit evidence.
The platform makes simulated connectors visible in both the API and interface. Its bundled fixtures are deterministic and synthetic; no source system, network service, or real person is contacted. The product supports staff decisions and does not automatically determine legal compliance.
Two Python packages currently ship in the same distribution: `dgpp` is the primary integrated application and `govprivacy` is a second local implementation with its own API and browser assets. The documentation and default commands focus on `dgpp`; tests cover both packages.

### 🎯 System Objectives

| Objective | Description |
|---|---|
| 🧭 Inventory | Maintain source, dataset, field, owner, glossary, lineage, and versioned contract metadata. |
| 🧪 Quality | Run bounded rules against synthetic connector rows and persist aggregate outcomes. |
| 🔏 Privacy | Record synthetic subject requests, approvals, consent, impact assessments, and exceptions. |
| 🧰 Controls | Evaluate role and classification access, configure retention, and preview masking. |
| 🧾 Evidence | Keep append-only audit events, evidence digests, and organization-scoped exports. |
| 🧱 Isolation | Attach users, records, and audit events to an organization boundary. |
| 🖥️ Local use | Offer an accessible browser workflow on loopback without a runtime dependency install. |
| 🧑‍⚖️ Human review | Keep approval decisions explicit and traceable to an authorized reviewer. |

---

</details>

## 🏗️ System Architecture

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Module Diagram

```mermaid
flowchart TB
  subgraph UI["Browser interface"]
    Browser["HTML form workflow\nJavaScript client"]
  end
  subgraph HTTP["HTTP boundary"]
    API["dgpp.api\nfixed routes and JSON limits"]
    Auth["dgpp.security\nlocal bearer sessions"]
  end
  subgraph Domain["Service layer"]
    Service["GovernanceService\nvalidation and capabilities"]
    Connectors["SyntheticConnector\nlocal deterministic fixtures"]
  end
  subgraph Persistence["Local persistence"]
    SQLite[("dgpp.storage\nSQLite records and audit chain")]
  end
  Browser --> API
  API --> Auth
  API --> Service
  Service --> Connectors
  Service --> SQLite
  style UI fill:#1e3a5f,color:#fff
  style HTTP fill:#1a3a1a,color:#fff
  style Domain fill:#3a1a1a,color:#fff
  style Persistence fill:#3a2a1a,color:#fff
```

### Architecture Layers

```mermaid
flowchart LR
  L1["Browser forms"] --> L2["HTTP API and auth"] --> L3["Governance service"] --> L4[("SQLite storage")]
  style L1 fill:#1565C0,color:#fff
  style L2 fill:#2E7D32,color:#fff
  style L3 fill:#6A1B9A,color:#fff
  style L4 fill:#BF360C,color:#fff
```

The two Python packages have separate browser entry points and service internals. `dgpp` is the documented primary interface; the `govprivacy` implementation remains present and is included in the test inventory.

---

</details>

## 🛠️ Technology Stack

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

<table>
<thead><tr><th>Layer</th><th>Technology</th><th>Version</th><th>Purpose</th></tr></thead>
<tbody>
<tr><td rowspan="3">Application</td><td>Python</td><td>3.11+</td><td>Service, HTTP API, validation, CLI, tests</td></tr>
<tr><td>Standard library</td><td>Built in</td><td>HTTP server, JSON, hashing, logging, unittest</td></tr>
<tr><td>Setuptools</td><td>&gt;=70 (build requirement)</td><td>Build the wheel and expose CLI entry points</td></tr>
<tr><td rowspan="2">Persistence</td><td>SQLite via sqlite3</td><td>Python bundled module</td><td>Tenant records and append-only audit events</td></tr>
<tr><td>SQLite schema</td><td>user_version initialized by code</td><td>Local durable state; no server database required</td></tr>
<tr><td rowspan="3">User interface</td><td>HTML</td><td>HTML5</td><td>Forms, navigation, demo flow and no-script notice</td></tr>
<tr><td>CSS</td><td>Plain stylesheet</td><td>Responsive layout and visible status feedback</td></tr>
<tr><td>JavaScript</td><td>Browser native</td><td>Fetch-based API client; no bundler or package</td></tr>
<tr><td>Verification</td><td>unittest and audit tool</td><td>146 tests; local tree audit</td><td>Workflow, boundaries, source scale and integrity</td></tr>
</tbody>
</table>

No runtime dependency is installed from a package index. The build backend is a build-time requirement; all application runtime modules come from Python's standard library.

---

</details>

## 🎨 Design Patterns Applied

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

| Pattern | Where | Rationale |
|---|---|---|
| Layered service boundary | `src/dgpp/api.py` → `src/dgpp/service.py` → `src/dgpp/storage.py` | HTTP parsing, domain operations, and persistence stay separately testable. |
| Repository | `src/dgpp/storage.py`, `Storage` | Tenant-scoped CRUD and transactions are centralized. |
| Policy / capability map | `src/dgpp/security.py`, `ROLE_CAPABILITIES` | Named capabilities are checked by service operations. |
| Strategy | `SyntheticConnector` providers in `src/dgpp/connectors.py` | Fixture providers share one connector contract and visible simulation flag. |
| Append-only event log | `Storage.append_audit` and SQLite triggers | Events link to earlier hashes and reject update/delete. |
| Command-line entry point | `src/dgpp/cli.py`, `main` | Diagnostics and loopback serving use explicit command modes. |
| Static browser client | `src/dgpp/web/app.js` | A small dependency-free client calls JSON routes and updates views. |
| Test fixtures | `tests/test_workflow.py`, `tests/test_workflows.py` | Isolated temporary databases keep repeatable scenarios. |

---

</details>

## 📁 Project Structure

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

```text
📦 data-governance-privacy-platform/
├── 📄 .gitignore               # local state and build exclusions
├── 📄 PLAN.md                   # staged delivery and verified progress
├── 📄 pyproject.toml            # packaging and console entry points
├── 📁 src/
│   ├── 📁 dgpp/                 # primary local platform package
│   │   ├── 📄 __init__.py       # public package description and diagnostics
│   │   ├── 📄 api.py            # bounded HTTP routes and static UI
│   │   ├── 📄 cli.py            # dgpp command entry point
│   │   ├── 📄 connectors.py     # two deterministic simulated sources
│   │   ├── 📄 models.py         # domain validation and identifiers
│   │   ├── 📄 security.py       # roles, passwords, sessions, limits
│   │   ├── 📄 service.py        # inventory and privacy workflows
│   │   ├── 📄 storage.py        # SQLite persistence and audit chain
│   │   └── 📁 web/              # packaged browser assets
│   │       ├── 📄 index.html  # primary application page
│   │       ├── 📄 app.js      # browser API client
│   │       └── 📄 styles.css  # primary application styles
│   └── 📁 govprivacy/           # second local implementation
│       ├── 📄 api.py           # alternate HTTP boundary
│       ├── 📄 auth.py          # alternate authentication
│       ├── 📄 cli.py           # alternate console command
│       ├── 📄 config.py        # local configuration values
│       ├── 📄 connectors.py    # local synthetic fixtures
│       ├── 📄 db.py            # alternate SQLite schema
│       ├── 📄 errors.py        # domain error types
│       ├── 📄 quality.py       # alternate quality engine
│       ├── 📄 security.py      # alternate security helpers
│       ├── 📄 service.py       # alternate governance workflows
│       └── 📄 validation.py    # alternate input validation
├── 📁 web/                      # govprivacy browser assets
│   ├── 📄 app.js                # govprivacy browser client
│   ├── 📄 index.html            # govprivacy page
│   └── 📄 styles.css             # govprivacy styles
├── 📁 tests/                    # HTTP, policies, security, workflows, audit
│   ├── 📄 test_api.py          # govprivacy HTTP boundary
│   ├── 📄 test_http_api.py     # dgpp HTTP integration
│   ├── 📄 test_policies.py     # policy workflows
│   ├── 📄 test_quality_security.py # quality and privacy guards
│   ├── 📄 test_scale_audit.py  # reproducible line-count audit
│   ├── 📄 test_security.py     # role and tenant isolation
│   ├── 📄 test_workflow.py     # primary workflow
│   └── 📄 test_workflows.py    # extended end-to-end workflows
├── 📁 tools/                    # audit and documentation tools
│   ├── 📄 audit_scale.py        # effective-line inventory tool
│   └── 📄 render_readmes.py     # synchronized multilingual guides
├── 📄 README.md                 # primary English guide
├── 📄 README_PT.md              # Brazilian Portuguese guide
└── 📄 README_ES.md              # Spanish guide
```

The tree shows both implementations because both are currently included by `pyproject.toml`. `dgpp` is the primary documented product entry point; each package has separate runtime state and web assets.

---

</details>

## 📦 System Modules

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### HTTP API and browser

`src/dgpp/api.py` owns the bounded HTTP boundary and serves the static client from `src/dgpp/web/`. The default listener accepts loopback hosts only. POST operations require JSON bodies; protected operations require a bearer session and role capability.

| Method | Route | Behavior |
|---|---|---|
| `GET` | `/api/health` | Health status; no identity details |
| `GET` | `/api/demo-info` | Synthetic demo account guidance |
| `POST` | `/api/login` | Create a process-local bearer session |
| `POST` | `/api/logout` | Revoke the current session |
| `GET` | `/api/me` | Current principal and role |
| `GET` | `/api/dashboard` | Tenant-scoped inventory summary |
| `GET` | `/api/collections` | Visible collection records |
| `GET` | `/api/connectors` | Simulated connector descriptors |
| `GET` | `/api/reports/export` | Minimized organization report |
| `GET` | `/api/audit/export` | Audit events and chain evidence |
| `POST` | `/api/sources` | Register a simulated source |
| `POST` | `/api/datasets` | Register a dataset schema |
| `POST` | `/api/datasets/{id}/classify` | Set field classifications |
| `POST` | `/api/datasets/{id}/masking-preview` | Preview an approved mask |
| `POST` | `/api/glossary` | Add a business term |
| `POST` | `/api/contracts` | Create the next contract version |
| `POST` | `/api/lineage` | Record an upstream relationship |
| `POST` | `/api/quality/rules` | Register a bounded rule |
| `POST` | `/api/quality/run` | Run rules against synthetic rows |
| `POST` | `/api/access-policies` | Register a role and label policy |
| `POST` | `/api/access/evaluate` | Evaluate a data access request |
| `POST` | `/api/retention-policies` | Set a retention duration |
| `POST` | `/api/retention/{id}/prune` | Prune eligible expired records |
| `POST` | `/api/masking-policies` | Register a safe mask strategy |
| `POST` | `/api/consents` | Record synthetic consent state |
| `POST` | `/api/consents/{id}/status` | Change consent lifecycle state |
| `POST` | `/api/privacy-requests` | Register access or deletion request |
| `POST` | `/api/privacy-requests/{id}/decide` | Approve or deny with reason code |
| `POST` | `/api/impact-assessments` | Record a structured assessment |
| `POST` | `/api/exceptions` | Request a time-bounded exception |
| `POST` | `/api/exceptions/{id}/decide` | Record an authorized exception decision |

---

### Domain and validation

`src/dgpp/models.py` defines supported collections, roles, classifications, quality rule kinds, request types, stable UUID rules, and bounded field validation. It rejects direct contact details in protected free text and restricts subject references to synthetic IDs.

| Public concept | Supported values |
|---|---|
| Roles | `admin`, `steward`, `privacy`, `approver`, `viewer` |
| Classifications | `public`, `internal`, `confidential`, `personal` |
| Quality | `not_null`, `unique`, `minimum_length`, `allowed_values` |
| Privacy request | `access`, `deletion`; decisions `approve`, `deny` |

---

### Governance service

`GovernanceService` in `src/dgpp/service.py` coordinates catalog, contract, quality, access, retention, masking, consent, impact, exception, approval, and export operations. A single service method performs capability checks, validates the tenant boundary, persists records, and appends audit evidence.

| Workflow group | Representative operations | Persistent output |
|---|---|---|
| Inventory | source, dataset, glossary, lineage, contract | tenant-scoped records |
| Quality | create rule, run rule set | aggregate run record |
| Privacy | request, consent, assessment, exception, decision | state and approval evidence |
| Controls | access evaluation, masking preview, retention prune | policy result and audit event |
| Reporting | dashboard, report export, audit export | minimized response and export event |

---

### Authentication and authorization

`Authenticator` in `src/dgpp/security.py` verifies PBKDF2 password hashes, rate-limits repeated account-name attempts, keeps token digests in process memory, and maps roles to named capabilities. Sessions expire and logout revokes them.

| Role | Typical responsibility |
|---|---|
| `admin` | local setup and retention administration |
| `steward` | catalog and policy maintenance |
| `privacy` | privacy request and consent review |
| `approver` | decision authority where capability allows |
| `viewer` | read-only workspace access |

---

### Persistence and evidence

`Storage` in `src/dgpp/storage.py` stores organizations, users, generic typed records, and audit events. Record primary keys include `organization_id`; audit event hashes include the previous hash and canonical event payload.

| Storage behavior | Implementation |
|---|---|
| Transactions | SQLite connection context with foreign keys and bounded wait |
| Record identity | `(organization_id, collection, id)` composite key |
| Audit integrity | per-organization sequence and SHA-256 chain |
| Audit immutability | SQLite triggers reject update and delete |
| File handling | creates parent directory and restricts local permissions when supported |

---

### Synthetic connector registry

`SyntheticConnector` in `src/dgpp/connectors.py` provides deterministic fixture rows, a stable field list, sample counts, and validation. `synthetic_csv` and `synthetic_events` are local examples and do not read files or reach a service.

| Connector | Sample rows | Example schema |
|---|---:|---|
| `synthetic_csv` | 5 | `record_key`, `region_code`, `account_tier`, `contact_tag` |
| `synthetic_events` | 4 | `event_key`, `channel`, `consent_state` |

---

### Browser interface

`src/dgpp/web/index.html`, `app.js`, and `styles.css` provide a no-build browser workflow with login, inventory forms, policy controls, privacy review, and exports. The root `web/` directory contains the separate `govprivacy` interface.

---

### Scale audit utility

`tools/audit_scale.py` inventories first-party Python, JavaScript, CSS, HTML, and script files under the project. It strips comments and Python docstrings, reports per-file effective lines, and exits nonzero when the configured scale threshold is unmet.

`POST /api/lineage/impact` returns shortest dependency paths and cycle groups for a bounded tenant snapshot. A partial snapshot is marked explicitly and requires human review.

`GET /api/datasets/{id}/lineage-impact` summarizes the complete recorded graph up to 10,000 lineage records; larger graphs are rejected rather than silently truncated. New dataset relationships are checked for cycles in the same transaction as insertion.

---

</details>

## 💼 Business Rules

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Inventory and quality

| # | Rule | Enforcement |
|---|---|---|
| BR-01 | A source must name a registered synthetic connector. | Connector registry validates the identifier and simulation flag before creation. |
| BR-02 | Dataset fields must match the source's declared schema. | Service validates field names, types, and field count before persistence. |
| BR-03 | Classification changes may mention only existing dataset fields. | Classification route validates the complete requested field map. |
| BR-04 | Quality rules may use only supported rule types and dataset fields. | Rule input is bounded; the runner reports counts and ratios, never offending values. |
| BR-05 | Contract versions are monotonic and preserve their captured schema. | Each contract write creates a new versioned record. |

### Privacy and authorization

| # | Rule | Enforcement |
|---|---|---|
| BR-06 | Privacy subjects use reserved synthetic references. | Validation rejects emails, phone numbers, and natural identifiers in subject fields. |
| BR-07 | Only privacy-capable roles can decide privacy requests. | Capability checks run before the transition is committed. |
| BR-08 | A decision cannot be overwritten after approval or denial. | Lifecycle checks reject a second decision and preserve earlier evidence. |

### Retention and evidence

| # | Rule | Enforcement |
|---|---|---|
| BR-09 | Retention pruning targets expired eligible records only. | The operation is bounded by policy and appends its own audit event. |
| BR-10 | Exports are tenant-scoped and auditable. | The export response is minimized and its generation is recorded in the chain. |

---

</details>

## ✅ Functional Requirements

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

| ID | Requirement | Priority | Status |
|---|---|---|---|
| FR-01 | Authenticate a local demo account | 🔴 High | ✅ Implemented |
| FR-02 | List demo account guidance without showing real identities | 🟡 Medium | ✅ Implemented |
| FR-03 | Create and list simulated source systems | 🔴 High | ✅ Implemented |
| FR-04 | Create dataset schemas and owners | 🔴 High | ✅ Implemented |
| FR-05 | Classify dataset fields | 🔴 High | ✅ Implemented |
| FR-06 | Maintain glossary terms | 🟡 Medium | ✅ Implemented |
| FR-07 | Record lineage relationships | 🟡 Medium | ✅ Implemented |
| FR-08 | Create immutable contract versions | 🟡 Medium | ✅ Implemented |
| FR-09 | Create and execute quality rules | 🔴 High | ✅ Implemented |
| FR-10 | Persist aggregate quality results | 🔴 High | ✅ Implemented |
| FR-11 | Create access policies and evaluate a request | 🔴 High | ✅ Implemented |
| FR-12 | Preview deterministic masking transformations | 🟡 Medium | ✅ Implemented |
| FR-13 | Set retention and prune expired operational data | 🟡 Medium | ✅ Implemented |
| FR-14 | Record consent and change its state | 🟡 Medium | ✅ Implemented |
| FR-15 | Register access or deletion requests | 🔴 High | ✅ Implemented |
| FR-16 | Require an authorized reviewer decision | 🔴 High | ✅ Implemented |
| FR-17 | Record impact assessments and exceptions | 🟡 Medium | ✅ Implemented |
| FR-18 | Create minimized JSON and audit exports | 🟡 Medium | ✅ Implemented |
| FR-19 | Verify hash-chain integrity | 🔴 High | ✅ Implemented |
| FR-20 | Isolate records and exports by organization | 🔴 High | ✅ Implemented |

Priority reflects operational importance for the demonstration, not a legal ranking.

---

</details>

## ⚡ Non-Functional Requirements

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

| ID | Category | Requirement | Target |
|---|---|---|---|
| NFR-01 | ⚡ Performance | Keep demo fixtures bounded | At most 500 rows per connector |
| NFR-02 | 🔐 Security | Bind embedded HTTP server to loopback | 127.0.0.1 or localhost only |
| NFR-03 | 🔐 Security | Bound JSON request size | Reject oversized bodies before parsing |
| NFR-04 | 🔐 Security | Avoid raw bodies and values in logs | Log method, route label, status, and error type |
| NFR-05 | 🔐 Security | Hash passwords and bearer tokens | PBKDF2 password hashes; token digest in process memory |
| NFR-06 | 🔐 Security | Enforce organization scoping | Every record key includes organization_id |
| NFR-07 | 🔐 Security | Preserve audit history | Append-only SQLite triggers and per-tenant hashes |
| NFR-08 | ♿ Accessibility | Use browser-native form controls | Keyboard-operable forms and clear labels |
| NFR-09 | 🧩 Compatibility | Support Python installations | Python 3.11 or newer |
| NFR-10 | 🧩 Compatibility | Avoid runtime package dependencies | Python standard library only |
| NFR-11 | 💾 Persistence | Persist operational state locally | SQLite file, configurable by flag or environment |
| NFR-12 | 🧪 Reproducibility | Keep fixtures deterministic | Bundled sample rows have stable schemas |
| NFR-13 | 🧹 Retention | Bound retention durations | Validated policy limits; explicit prune action |
| NFR-14 | 📦 Packaging | Include primary UI assets in wheel | Setuptools package-data configuration |
| NFR-15 | ⚖️ Governance | Avoid automated legal conclusions | Review and decisions remain human responsibilities |

The targets are implementation properties or explicit local bounds. They are not service-level guarantees.

---

</details>

## 🗄️ Data Model

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Entity-Relationship Diagram

```mermaid
erDiagram
  ORGANIZATIONS ||--o{ USERS : contains
  ORGANIZATIONS ||--o{ RECORDS : scopes
  ORGANIZATIONS ||--o{ AUDIT_EVENTS : records
  USERS ||--o{ AUDIT_EVENTS : acts
  ORGANIZATIONS {
    TEXT id PK "Opaque identifier"
    TEXT name
    TEXT created_at
  }
  USERS {
    TEXT id PK "Opaque identifier"
    TEXT organization_id FK "Owning organization"
    TEXT username
    TEXT password_hash
    TEXT role
    INTEGER active
  }
  RECORDS {
    TEXT organization_id PK
    TEXT collection PK "Record type"
    TEXT id PK "Opaque identifier"
    TEXT payload "Canonical JSON record"
    TEXT created_at
    TEXT updated_at
  }
  AUDIT_EVENTS {
    TEXT organization_id PK
    INTEGER sequence PK "Tenant audit order"
    TEXT actor_id
    TEXT action
    TEXT metadata
    TEXT previous_hash
    TEXT event_hash "Digest of this event"
  }
```

### Storage schema and record shape

Operational domain collections use a typed `collection` name and a JSON payload inside the generic `records` table. The organization ID is part of the database key, while audit rows have an independent per-organization sequence.

| Table | Key | Purpose |
|---|---|---|
| `organizations` | `id` | Organization boundary and display name |
| `users` | `id`; unique organization/name | Local demo identity, password hash, role and active state |
| `records` | organization, collection, record ID | Catalog, policy, privacy and quality records |
| `audit_events` | organization, sequence | Actor, action, resource, metadata, time and hash chain |

### Record collections

| Inventory | Quality and controls | Privacy and evidence |
|---|---|---|
| `sources`, `datasets`, `glossary`, `lineage`, `contracts` | `quality_rules`, `quality_runs`, `access_policies`, `retention_policies`, `masking_policies` | `consents`, `privacy_requests`, `impact_assessments`, `exceptions`, `approvals` |

Schema evolution uses SQLite's `user_version`. JSON is encoded with stable key ordering before hashing. Audit metadata is sanitized before storage, and export responses omit subject references.

---

</details>

## 🔄 System Flows

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Source, schema, and quality run

```mermaid
sequenceDiagram
  autonumber
  actor User as 🧑 Steward
  participant UI as 🖥️ Browser
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  User->>UI: choose simulated connector
  UI->>API: POST source and dataset schema
  API->>Svc: authenticate, validate role and fields
  Svc->>DB: save tenant-scoped records
  User->>UI: classify fields and create rule
  UI->>API: POST quality run
  API->>Svc: evaluate bounded fixture rows
  Svc->>DB: save aggregate result and audit event
  API-->>UI: counts, pass ratio, and run reference
```

The response contains aggregate counts, never individual fixture values that failed a rule.

### Privacy request, approval, and evidence

```mermaid
sequenceDiagram
  autonumber
  actor Requester as 🧑 Requester
  actor Reviewer as 🧑‍⚖️ Privacy reviewer
  participant API as 🔌 API
  participant Svc as 🧭 Service
  participant DB as 🗄️ SQLite
  Requester->>API: submit synthetic subject reference
  API->>Svc: validate request and capability
  Svc->>DB: save minimized request and audit event
  Reviewer->>API: decide with a reason code
  API->>Svc: verify privacy role and pending state
  Svc->>DB: save decision, digest, and approval evidence
  Reviewer->>API: fulfill an approved request (simulated)
  Svc->>DB: record fulfillment and append audit evidence
  API-->>Requester: show status and evidence reference
```

A deletion operation is simulated and follows approval; it does not contact a production system.

### Access request and masking preview

```mermaid
flowchart TD
  A["Authenticated role"] --> B{"Policy allows role?"}
  B -- no --> C["Deny and audit result"]
  B -- yes --> D{"Classification within ceiling?"}
  D -- no --> C
  D -- yes --> E["Return minimized permitted result"]
  E --> F["Optional deterministic mask preview"]
```

An access decision depends on both the configured role list and the maximum permitted classification.

### Privacy request lifecycle

```mermaid
stateDiagram-v2
  [*] --> pending
  pending --> approved: authorized reason code
  pending --> denied: authorized reason code
  approved --> fulfilled: simulated action and evidence
  denied --> [*]
  fulfilled --> [*]
```

Only a pending request can receive its first decision; the record retains evidence references.

### Retention and audit lifecycle

```mermaid
flowchart TD
  A["Admin selects retention policy"] --> B["Validate duration and target"]
  B --> C["Identify expired eligible records"]
  C --> D["Prune allowed operational records"]
  D --> E["Preserve audit evidence"]
  E --> F["Append event and verify chain"]
```

Pruning is bounded to eligible records and keeps the evidence trail available for verification.

---

</details>

## 🔐 Security

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Implemented Controls

| Control | Implementation | Effect |
|---|---|---|
| Tenant scoping | Storage queries require an organization identifier and composite record key. | Prevents ordinary API reads from crossing organizations. |
| Role capabilities | Authenticator maps demo roles to explicit capabilities before service calls. | Blocks unauthorized catalog, policy, and approval mutations. |
| Password handling | Local seeded password material is salted and derived with PBKDF2-HMAC-SHA256. | Avoids storing a directly reusable plaintext password. |
| Session handling | Bearer tokens are short-lived and their digests live in a process-local session map. | Logout revokes the session; restart clears all sessions. |
| Audit integrity | SQLite triggers forbid event update/delete and hashes chain events per organization. | Tampering is detectable by verification; this is not remote immutable storage. |
| Input minimization | Subject references use a synthetic format and free text rejects direct contact details. | Reduces collection of identifiable values in this demonstration. |
| Log minimization | Logs use fixed route labels and omit request bodies, query values, subjects, and notes. | Operational errors remain useful without logging sensitive payloads. |
| Exports | Exports are tenant-scoped and add an audit event. | Provides reviewable evidence of report generation. |

### Known Security Limitations

> [!WARNING]
> This is a local demonstration. Do not expose the embedded server to an untrusted network or use real personal data.

| Limitation | Risk | Mitigation path |
|---|---|---|
| Local demo passwords | Not suitable for production authentication | Integrate an external identity provider |
| Memory-only sessions | Sessions end on process restart and do not scale across workers | Use a protected shared session store |
| No TLS termination | Traffic protection depends on loopback boundary | Deploy behind a reviewed HTTPS reverse proxy |
| SQLite at rest | Application does not encrypt the database file | Use managed encrypted storage and backups |
| Synthetic-only connectors | No live source synchronization | Add reviewed connector adapters and secrets management |
| Human review required | No automatic legal interpretation or certification | Require qualified review of applicable obligations |

---

</details>

## 🚀 Installation & Execution

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Prerequisites

- Python 3.11 or newer.
- A modern browser with JavaScript enabled for the interactive interface.
- No database server and no runtime package installation.

### Build

```powershell
# From the project root; setuptools is needed only for building.
python -m pip wheel --no-deps --no-build-isolation --wheel-dir dist .
```

### Execution

```powershell
$env:PYTHONPATH = 'src'
# Start the primary app on loopback with a local SQLite file.
python -m dgpp.cli --host 127.0.0.1 --port 8765
# Open http://127.0.0.1:8765 in a browser.
# Show the machine-readable implementation description.
python -m dgpp.cli --describe
# Initialize a temporary database and check schema, fixtures, and audit chains.
python -m dgpp.cli --check
# Set a separate database path without changing source files.
$env:DGPP_DATABASE = '.state/demo.sqlite3'
python -m dgpp.cli
```

Demo users are listed at `/api/demo-info`; they are synthetic local accounts. The embedded HTTP server refuses non-loopback bind hosts.

| Target | Command |
|---|---|
| Serve primary application | `python -m dgpp.cli` or installed `dgpp` |
| Runtime check | `python -m dgpp.cli --check` |
| Describe capabilities | `python -m dgpp.cli --describe` |
| Alternate package | `python -m govprivacy.cli` or installed `govprivacy-platform` |
| Run tests | `$env:PYTHONPATH='src'; python -m unittest discover -s tests -v` |
| Audit file scale | `python tools/audit_scale.py` |

| Build setting | Value |
|---|---|
| Build backend | `setuptools.build_meta` |
| Package source root | `src/` |
| Runtime dependencies | none |
| Python requirement | `>=3.11` |
| Primary entry point | `dgpp = dgpp.cli:main` |
| UI assets | bundled in `dgpp/web/`; alternate data files under `share/` |

---

</details>

## 🧪 Automated Tests

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Test Architecture

```mermaid
flowchart LR
  Models["Domain and validation tests"] --> Service["Service workflow tests"]
  API["HTTP boundary tests"] --> Service
  Security["Tenant and role tests"] --> Store[("Temporary SQLite")]
  Audit["Scale audit tests"] --> Files["Temporary source trees"]
```

The test suite uses `unittest`, temporary database files, in-process service instances, and a loopback HTTP server for end-to-end boundaries.

| Test file | Scope |
|---|---|
| `tests/test_api.py` | HTTP boundary, headers, role limits, cross-origin requests, and log minimization |
| `tests/test_http_api.py` | Real loopback requests, static files, authentication, route limits, and workflow |
| `tests/test_policies.py` | Access, consent, exceptions, impact, masking, retention, and export policies |
| `tests/test_quality_security.py` | Input bounds, rule behavior, sanitization, hashes, and connector registry |
| `tests/test_security.py` | Sessions, password storage, tenant isolation, and role authorization |
| `tests/test_workflow.py` | Primary catalog, quality, approval, and evidence workflow |
| `tests/test_workflows.py` | Versioned contracts, privacy lifecycle, exports, lineage, and retention |
| `tests/test_scale_audit.py` | Effective-line counting, comment handling, paths, and unmet threshold status |

### Running the Tests

```powershell
# Run every test, with source packages importable from this checkout.
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
# Check Python syntax without starting the server.
python -m compileall -q src tools tests
# Check browser JavaScript syntax when Node.js is available.
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Manual Acceptance Checklist

| Step | Expected result |
|---|---|
| 1. Open the root URL | Login form and simulated demo notice appear. |
| 2. Sign in with a demo role | Dashboard is limited to that role and organization. |
| 3. Create a source and dataset | Schema fields and synthetic connector are visible. |
| 4. Classify fields and run quality | Aggregate pass and failure counts are displayed. |
| 5. Register a synthetic subject request | Request appears pending without a natural identifier. |
| 6. Sign in as privacy reviewer | Authorized reviewer can decide with a reason code. |
| 7. Review evidence and export | Decision reference and audit event are visible. |
| 8. Check another organization | Records from the first organization remain hidden. |

---

</details>

## 📊 Metrics & Monitoring

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

### Codebase Metrics

| Metric | Verified value | Method |
|---|---:|---|
| Eligible first-party code, test, or script files | 43 | `python tools/audit_scale.py` |
| Files with at least 101 effective lines | 37 | Comments and docstrings excluded |
| Files below 101 effective lines | 6 | Listed individually by the tool |
| Required qualifying files | 1,001 | User-requested scale threshold |
| Scale requirement | Not met | Auditor exit code is nonzero |
| Automated tests | 146 | `unittest discover -s tests -v` |
| Simulated connectors | 2 | Validated from connector registry |
| Runtime dependencies | 0 | `pyproject.toml` |

### Runtime Signals

| Signal | Source | Safe interpretation |
|---|---|---|
| Health response | `GET /api/health` | HTTP process is serving. |
| Runtime diagnostics | `python -m dgpp.cli --check` | Temporary schema, audit chain, and fixture checks pass. |
| Audit chain | `Storage.verify_audit` | Detects mismatched sequence, link, or digest. |
| Quality run | `quality_runs` collection | Aggregate rule outcomes for one dataset. |
| Access evaluation | `/api/access/evaluate` | Role and classification policy result. |
| Export audit | audit event record | A report or audit export was requested. |

### Diagnostic Commands

```powershell
python -m dgpp.cli --check
python -m dgpp.cli --describe
python tools/audit_scale.py
python tools/audit_scale.py --json
python tools/audit_scale.py --strict
python -m unittest discover -s tests -v
python -m compileall -q src tools tests
node --check src/dgpp/web/app.js
node --check web/app.js
```

### Return and Status Codes

| Context | Code / status | Meaning |
|---|---|---|
| CLI normal serve shutdown | `0` | Server stopped cleanly. |
| CLI invalid arguments or bind host | `2` | Configuration rejected. |
| CLI runtime check | `0` / `1` | Healthy / diagnostic check failed. |
| Scale audit | `0` / `2` | Requirement met / threshold unmet. |
| API success | `2xx` | Route completed. |
| API invalid input | `400` | Request failed validation. |
| API unauthenticated / forbidden | `401` / `403` | Session missing or role denied. |
| API missing / conflict | `404` / `409` | Resource hidden/missing or invalid state transition. |

---

</details>

## ⚠️ Known Limitations

<details>
<summary>▶️ <strong>Click to expand / collapse this section</strong></summary>

> [!IMPORTANT]
> The project is an operational support tool for people. It does not certify compliance or replace qualified legal and security review.

| Category | Issue | Status |
|---|---|---|
| ⚠️ Local identity | Seeded demo accounts and in-memory sessions are not an enterprise identity provider. | 🟠 Open |
| ⚠️ Transport | The embedded server does not terminate TLS and listens only on loopback. | 🟠 Open |
| 💾 Database | SQLite files are not encrypted at rest by the application. | 🟠 Open |
| 🗄️ Backups | No managed backup or recovery service is included. | 🟠 Open |
| 🔌 Connectors | Both bundled sources are fixtures, not production connectors. | ➕ Intentional |
| 🧾 Legal review | The product cannot determine whether an organization complies with law. | ➕ Intentional |
| 🧩 Duplicate packages | `dgpp` and `govprivacy` overlap and expose separate interfaces. | 🟠 Open |
| 📈 Scale target | The requested 1,001 qualifying files is not met by this compact product. | 🟠 Open |
| 🌐 Deployment | No production reverse proxy, multi-host session store, or service manager is supplied. | 🟠 Open |
| 📡 External telemetry | No metrics exporter or remote alert service is included. | ➕ Intentional |

> [!TIP]
> The highest-value next step is to converge the overlapping packages behind a tested compatibility boundary before expanding integrations.

---

</details>

---

<div align="center">

---

### 🛡️ Data Governance & Privacy Platform

*Operational clarity is part of responsible data work.*

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square) ![SQLite](https://img.shields.io/badge/SQLite-local-003B57?style=flat-square) ![Tests](https://img.shields.io/badge/tests-146-6A1B9A?style=flat-square) ![Scale](https://img.shields.io/badge/scale-37_of_1001-C62828?style=flat-square)

<br/>

```text
"Operational clarity is part of responsible data work.
Good evidence helps people make careful decisions."
```

</div>
