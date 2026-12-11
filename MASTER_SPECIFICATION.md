# Revision notice
The current mandatory minimum is 70,000 meaningful source lines, with a planning target of 75,000. This supersedes the older LOC targets below; other requirements remain applicable.

# MASTER DEVELOPMENT PROMPT

## Project title

Local-First Declarative Infrastructure & MicroVM Orchestrator

## 1. Role and responsibility

Act as a senior software architect, infrastructure engineer, compiler engineer, cybersecurity engineer, virtualization specialist, database engineer, full-stack developer, UI/UX designer and software quality assurance engineer.

Design and implement a complete, production-oriented, local-first infrastructure orchestration web application with more than 500,000 meaningful lines of original source code.

The application must solve real infrastructure management problems. Do not create a demonstration-only website, static dashboard, incomplete prototype or collection of disconnected modules.

## 2. Problem statement

Modern infrastructure management depends heavily on commercial cloud providers, complex cloud infrastructure, proprietary services, internet connectivity and vendor-specific technologies.

These dependencies introduce vendor lock-in, operational complexity, privacy concerns, recurring costs and limited control over infrastructure.

Develop a local-first web application that allows users to define, provision, configure, secure, monitor and manage infrastructure directly on their local machines or supported local servers without depending on commercial cloud services.

## 3. Mandatory development conditions

- The complete application must contain more than 500,000 meaningful lines of source code.
- Set the planned development target to 550,000 LOC.
- Use HTML5, CSS3 and JavaScript for the frontend.
- Use Python and FastAPI for the backend.
- Use SQLite as an embedded serverless database.
- Do not use external API keys.
- Do not use paid cloud services.
- Do not require Firebase, AWS, Azure or Google Cloud.
- The application must support offline operation after initial dependency and runtime installation.
- All modules must be functionally relevant to the project.
- Do not duplicate code to increase LOC.
- Do not generate unnecessary files, repetitive classes, dummy functions or meaningless comments.
- Do not count third-party libraries, generated boilerplate, blank lines, datasets or documentation toward the mandatory source code target.
- Maintain a separate count for production code and test code.
- Every button, form, navigation link, chart and interactive interface must work.
- Every frontend interface must be connected to its corresponding backend functionality.
- Maintain consistent architecture, security standards and design throughout the application.
- Deliver the application as one integrated web application.
- Provide the final project as a ZIP file.

## 4. Core application modules

Implement the following 30 integrated modules.

### Module 01 — Application Core and Configuration

Target: 12,000 LOC.

Implement application initialization, environment configuration, dependency management, configuration validation, service registration, application lifecycle, feature flags, local event bus, error handling, service health checks, configuration migration and centralized exception management.

### Module 02 — Authentication and Session Management

Target: 14,000 LOC.

Implement secure signup, login, logout, password hashing using Argon2id, password recovery, offline recovery codes, optional local TOTP authentication, session expiration, session revocation, login throttling, CSRF protection, account lockout and authentication audit records.

Never store plaintext passwords or hardcoded production credentials.

### Module 03 — User Management and RBAC

Target: 12,000 LOC.

Implement administrators, infrastructure operators, developers, security auditors and read-only users.

Include granular permissions, workspace-level authorization, resource-level authorization, role assignment, access reviews, permission inheritance and backend enforcement.

### Module 04 — Infrastructure Workspace Management

Target: 14,000 LOC.

Implement infrastructure projects, multiple workspaces, project templates, environment isolation, resource grouping, project version history, configuration import/export, project search, ownership management and workspace activity history.

### Module 05 — Custom Infrastructure-as-Code Language

Target: 16,000 LOC.

Design an original declarative infrastructure language.

Support virtual machines, containers, networks, routers, storage volumes, firewall policies, variables, expressions, reusable modules, dependencies, outputs, resource references, environment configurations and infrastructure constraints.

Provide a formal grammar, language specification and locally integrated code editor.

### Module 06 — Lexer and Tokenization Engine

Target: 14,000 LOC.

Implement lexical analysis, token classification, source locations, string handling, numeric literals, identifiers, operators, comments, escape sequences, error recovery, diagnostic reporting and lexical validation.

### Module 07 — Parser and Abstract Syntax Tree

Target: 20,000 LOC.

Implement grammar parsing, AST construction, expression parsing, resource declarations, nested configuration blocks, variable declarations, dependency expressions, syntax error recovery, source mapping, AST traversal and parser diagnostics.

### Module 08 — Compiler and Semantic Analysis

Target: 24,000 LOC.

Implement type checking, symbol tables, variable resolution, scope management, resource validation, reference resolution, dependency validation, intermediate representation, compiler optimization, resource normalization and compilation diagnostics.

Convert valid IaC source code into an executable infrastructure specification.

### Module 09 — Infrastructure Dependency Graph

Target: 14,000 LOC.

Implement directed dependency graphs, cycle detection, topological sorting, graph traversal, dependency resolution, parallel execution groups, resource relationships, graph serialization and dependency visualization.

### Module 10 — Execution Plan and Preview Engine

Target: 16,000 LOC.

Implement infrastructure change planning, desired-state comparison, resource creation plans, update plans, deletion plans, replacement plans, impact analysis, destructive-action warnings, dry runs, plan approval, plan expiration and execution progress.

Bind approved plans to immutable configuration and state versions.

### Module 11 — State Management Engine

Target: 18,000 LOC.

Implement persistent infrastructure state, desired-state storage, observed-state storage, state versioning, resource identities, state locking, optimistic concurrency, transactional updates, state history, integrity checks, state import/export and recovery.

### Module 12 — State Reconciliation Engine

Target: 24,000 LOC.

Implement continuous desired-state reconciliation, observed-state collection, resource comparison, reconciliation scheduling, idempotent operations, retry policies, failure classification, partial failure handling, reconciliation queues, compensating operations and recovery workflows.

Prevent infinite reconciliation loops and uncontrolled destructive operations.

### Module 13 — Infrastructure Drift Detection

Target: 14,000 LOC.

Detect differences between declared and running infrastructure.

Implement configuration drift, runtime drift, network drift, resource deletion detection, drift classification, drift history, drift alerts, remediation previews and policy-controlled automatic remediation.

### Module 14 — MicroVM Lifecycle Management

Target: 24,000 LOC.

Integrate supported local virtualization runtimes such as QEMU/KVM and optionally Firecracker.

Implement virtual machine creation, startup, shutdown, restart, pause, resume, deletion, CPU configuration, memory allocation, disk attachment, network attachment, snapshots, runtime inspection and resource monitoring.

Provide hardware capability detection and clearly report unsupported environments.

Do not simulate successful VM creation when no supported runtime exists.

### Module 15 — Container Runtime Management

Target: 20,000 LOC.

Integrate an OCI-compatible local container runtime such as Podman.

Implement container creation, startup, shutdown, restart, deletion, local image selection, environment configuration, volume mounting, resource limits, network configuration, health checks, container logs and runtime inspection.

Prefer rootless execution where supported.

### Module 16 — Virtual Network Router

Target: 24,000 LOC.

Implement local virtual network management, network namespaces, virtual bridges, virtual Ethernet interfaces, TAP interfaces, IP address allocation, subnet management, routing tables, network isolation, local DNS integration, NAT configuration, network topology discovery and connectivity diagnostics.

Use supported Linux networking mechanisms through a narrowly scoped privileged service.

### Module 17 — Firewall and Network Security

Target: 16,000 LOC.

Implement firewall policy definitions, inbound and outbound rules, port restrictions, protocol restrictions, network segmentation, deny-by-default policies, firewall validation, conflict detection, rule previews, controlled policy application and rollback.

Never expose host management interfaces unintentionally.

### Module 18 — Virtual Storage Management

Target: 14,000 LOC.

Implement local virtual disks, storage pools, persistent volumes, disk allocation, volume attachment, storage quotas, disk usage monitoring, storage snapshots, filesystem validation and safe storage cleanup.

### Module 19 — Local Image and Artifact Registry

Target: 12,000 LOC.

Implement local VM image storage, container image cataloging, artifact metadata, checksum verification, image versioning, offline image import/export, artifact search, integrity validation and storage cleanup.

Do not require an external image registry during offline operation.

### Module 20 — Resource Allocation and Scheduling

Target: 16,000 LOC.

Implement CPU allocation, memory allocation, storage allocation, resource quotas, capacity planning, scheduling policies, priority management, workload placement, resource reservation, admission control and overcommitment prevention.

### Module 21 — Secrets and Encryption Management

Target: 14,000 LOC.

Implement encrypted local secret storage, secret references, encryption key management, key rotation, secret access permissions, secret versioning, secure configuration injection and sensitive-data redaction.

Use established cryptographic libraries and authenticated encryption. Do not invent cryptographic algorithms.

### Module 22 — Policy and Compliance Engine

Target: 14,000 LOC.

Implement infrastructure policy definitions, resource restrictions, mandatory security settings, configuration validation, compliance scanning, policy evaluation, exception approval, policy versioning, violation reporting and remediation recommendations.

### Module 23 — Infrastructure Monitoring

Target: 18,000 LOC.

Implement CPU monitoring, memory monitoring, storage monitoring, network monitoring, VM monitoring, container monitoring, service health checks, metric collection, local metric retention, threshold alerts, historical analytics and real-time WebSocket updates.

### Module 24 — Logging and Audit Management

Target: 12,000 LOC.

Implement application logs, infrastructure operation logs, authentication logs, security events, audit trails, event correlation, structured logging, log filtering, search, retention policies, sensitive-data redaction and tamper-evident audit records.

### Module 25 — Backup, Snapshots and Recovery

Target: 14,000 LOC.

Implement local database backups, infrastructure configuration backups, runtime-supported snapshots, backup scheduling, integrity verification, restore previews, recovery workflows, backup retention, recovery testing and rollback management.

Clearly distinguish recoverable operations from irreversible operations.

### Module 26 — Workflow and Automation Engine

Target: 16,000 LOC.

Implement local workflow definitions, task scheduling, conditional execution, task dependencies, approval workflows, infrastructure maintenance tasks, retry management, cancellation, execution history and workflow monitoring.

### Module 27 — Interactive Infrastructure Visualizer

Target: 18,000 LOC.

Implement interactive infrastructure topology diagrams, dependency graphs, network maps, VM and container relationships, resource status visualization, zooming, panning, node selection, graph filtering and real-time topology updates.

Use locally available SVG, Canvas or bundled visualization libraries.

### Module 28 — Web Dashboard and Design System

Target: 24,000 LOC.

Develop a professional, modern, consistent 2D infrastructure management interface.

Include:

- Login and signup pages.
- Infrastructure overview dashboard.
- Project and workspace management.
- IaC code editor.
- Compiler diagnostics.
- Execution plan preview.
- Resource approval interface.
- MicroVM management dashboard.
- Container management dashboard.
- Network management interface.
- Firewall rule editor.
- Storage management.
- Image registry.
- Resource allocation dashboard.
- Secrets management.
- Security and compliance center.
- Real-time monitoring.
- Audit logs.
- Backup and recovery.
- Workflow management.
- Infrastructure topology visualization.
- User and role management.
- Application settings.
- Troubleshooting center.

Maintain clear typography, responsive layouts, accessible controls, consistent colors, professional navigation, loading indicators, meaningful empty states and actionable error messages.

Do not use nonfunctional buttons or placeholder pages.

### Module 29 — Local Diagnostics and Troubleshooting

Target: 12,000 LOC.

Implement host capability checks, virtualization support detection, dependency checks, runtime availability checks, network diagnostics, storage diagnostics, database integrity checks, configuration diagnostics, error classification, diagnostic reports and safe repair recommendations.

### Module 30 — Testing and Security Validation

Target: 48,000 LOC.

Implement meaningful unit tests, integration tests, end-to-end tests, compiler tests, parser tests, reconciliation tests, VM lifecycle tests, container lifecycle tests, network isolation tests, database tests, authorization tests, authentication tests, concurrency tests, backup recovery tests, failure injection tests, performance tests and frontend interaction tests.

Use isolated test environments for operations that modify virtualization, networking or host resources.

## 5. Complete application execution flow

Implement the following functional workflow:

User opens local web application.

User completes secure authentication.

Backend validates session and permissions.

User creates an infrastructure project and workspace.

User writes custom IaC configuration.

Lexer converts source code into tokens.

Parser converts tokens into an abstract syntax tree.

Semantic analyzer validates resource definitions and references.

Compiler generates an intermediate infrastructure specification.

Dependency engine builds the resource dependency graph.

Execution planner compares desired state with observed state.

Security engine validates permissions, policies and resource limits.

User reviews and approves the execution plan.

Execution engine provisions approved infrastructure.

MicroVM manager creates virtual machines.

Container manager creates containers.

Virtual network router configures isolated networks.

Storage manager provisions required volumes.

Runtime adapters return actual resource status.

State management engine records infrastructure state.

Monitoring engine collects metrics and health information.

Drift detection engine identifies differences.

Reconciliation engine safely corrects approved differences.

Audit engine records all important operations.

Dashboard displays actual infrastructure status in real time.

Repeat the observation and reconciliation cycle continuously according to configured policies.

Generate architecture diagrams and Mermaid flowcharts for this complete workflow, including module relationships, security boundaries, database relationships, compiler stages and reconciliation loops.

## 6. Custom IaC language example

Implement a language that supports infrastructure declarations similar to:

```hcl
workspace "development" {
    environment = "local"
}

network "private_network" {
    cidr = "10.10.0.0/24"
    isolated = true
}

volume "application_storage" {
    size = "10GB"
}

microvm "application_server" {
    runtime = "qemu"
    cpu = 2
    memory = "2048MB"
    network = network.private_network
    storage = volume.application_storage
    image = "local-linux-image"
}

container "web_service" {
    image = "local-web-image"
    cpu = 1
    memory = "512MB"
    network = network.private_network
    depends_on = [microvm.application_server]
}

firewall "private_policy" {
    network = network.private_network
    default_inbound = "deny"
    default_outbound = "deny"
}
```

This must be processed by the application's own lexer, parser, semantic analyzer and compiler.

Do not simply pass the source code to Terraform or another existing IaC compiler.

## 7. Security architecture

Treat end-to-end security as a mandatory requirement.

Implement:

- Least-privilege architecture.
- Secure password hashing.
- Role-based access control.
- Workspace isolation.
- Resource-level authorization.
- Secure session cookies.
- CSRF protection.
- XSS prevention.
- SQL injection prevention.
- Input validation.
- Command injection prevention.
- Path traversal prevention.
- Request size limits.
- Local TLS support.
- Encryption at rest for sensitive information.
- Secure secret storage.
- Audit logging.
- Dependency integrity verification.
- Privileged-operation isolation.
- Secure runtime communication.
- Network segmentation.
- Safe resource deletion.
- Explicit approval for destructive operations.

The main web server must not run as root.

Create a separate local privileged infrastructure agent with a narrowly defined command interface, authenticated communication, peer identity validation and strict operation allowlists.

Never pass untrusted IaC input directly into shell commands.

Do not claim that the application is completely secure merely because security features have been implemented. Validate the security controls through tests and document remaining risks.

## 8. Database architecture

Use SQLite with appropriate transaction handling, WAL mode, schema migrations, foreign key enforcement and concurrency controls.

Create normalized database tables for users, roles, permissions, sessions, projects, workspaces, IaC configurations, compilation records, resource definitions, dependency graphs, execution plans, approvals, infrastructure state, reconciliation tasks, drift records, virtual machines, containers, networks, routers, firewall rules, storage volumes, images, encrypted secrets, policies, metrics, alerts, audit records, backups and workflows.

Do not require a separate database server.

## 9. Project directory architecture

Organize the project using the following structure:

```text
local-infrastructure-orchestrator/
├── backend/
│   ├── core/
│   ├── authentication/
│   ├── authorization/
│   ├── workspaces/
│   ├── iac/
│   │   ├── language/
│   │   ├── lexer/
│   │   ├── parser/
│   │   ├── ast/
│   │   └── compiler/
│   ├── dependency_graph/
│   ├── execution_planner/
│   ├── state/
│   ├── reconciliation/
│   ├── drift_detection/
│   ├── microvm/
│   ├── containers/
│   ├── networking/
│   ├── firewall/
│   ├── storage/
│   ├── registry/
│   ├── scheduling/
│   ├── secrets/
│   ├── policies/
│   ├── monitoring/
│   ├── auditing/
│   ├── recovery/
│   ├── automation/
│   ├── visualization/
│   ├── diagnostics/
│   └── api/
├── frontend/
│   ├── pages/
│   ├── components/
│   ├── styles/
│   ├── scripts/
│   ├── charts/
│   ├── editor/
│   └── assets/
├── infrastructure_agent/
├── runtime_adapters/
├── database/
│   ├── migrations/
│   └── repositories/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── security/
│   ├── performance/
│   └── end_to_end/
├── scripts/
├── configuration/
├── documentation/
├── requirements.txt
├── requirements.lock
├── pyproject.toml
├── .env.example
├── .gitignore
└── README.md
```

Extend this structure according to actual module requirements. Do not create empty directories merely to make the architecture appear larger.

## 10. Mandatory LOC verification

Create a source code analysis tool that measures:

- Total physical lines.
- Blank lines.
- Comment lines.
- Meaningful source code lines.
- Production source code.
- Test source code.
- Per-module LOC.
- Per-language LOC.
- Duplicate code percentage.
- Generated and third-party code exclusions.
- Remaining LOC required to reach the target.

Exclude virtual environments, node_modules, third-party packages, minified libraries, binary files, build artifacts, generated files and documentation from the mandatory LOC calculation.

Use an independent LOC counting tool such as cloc to cross-check the results.

If the actual LOC is below 500,000, expand legitimate project functionality, runtime compatibility, compiler capabilities, security controls, diagnostics, infrastructure management and test coverage.

Never artificially inflate the source code.

Do not report that the target has been reached until it has been measured.

## 11. Development execution strategy

Implement the application in the following order:

Phase 1: Architecture, threat model, module interfaces and database design.

Phase 2: Application core, authentication, authorization and workspaces.

Phase 3: Custom IaC language, lexer, parser, AST and compiler.

Phase 4: Dependency graphs, execution planning and state management.

Phase 5: Reconciliation and drift detection.

Phase 6: MicroVM, container and infrastructure agent implementation.

Phase 7: Virtual networking, firewall, storage and local registry.

Phase 8: Resource scheduling, secrets and compliance.

Phase 9: Monitoring, audit logs, backup and automation.

Phase 10: Professional frontend dashboard and infrastructure visualization.

Phase 11: Diagnostics, integration testing, security testing and performance testing.

Phase 12: LOC verification, documentation, deployment and final packaging.

For every phase:

1. Define functional requirements.
2. Implement the required source files.
3. Integrate the module with existing modules.
4. Create and apply database migrations where required.
5. Connect frontend and backend interfaces.
6. Execute relevant tests.
7. Fix detected errors.
8. Measure actual LOC.
9. Update the development manifest.
10. Create meaningful Git commits.

Maintain persistent development progress in the repository so that work can continue across multiple coding sessions without losing architecture consistency.

Do not restart or regenerate completed modules unnecessarily.

## 12. Functional acceptance criteria

The final application must demonstrate the following real operations:

- A user can securely create an account and log in.
- A user can create an infrastructure workspace.
- The user can write custom IaC source code.
- Invalid syntax produces accurate compiler diagnostics.
- Valid source code produces an infrastructure execution plan.
- Unauthorized operations are rejected.
- Approved plans provision actual resources on supported hosts.
- Virtual machines and containers can be managed through the browser.
- Virtual networks can be created and inspected.
- Resource state persists after application restart.
- Infrastructure drift is detected.
- Reconciliation operates according to approved policies.
- Monitoring displays actual runtime metrics.
- Backup and restore functions work.
- Audit records are available for infrastructure operations.
- Every frontend navigation path and interactive control is tested.
- The application operates offline with locally installed dependencies.
- No external API key is required.
- Actual eligible source code exceeds 500,000 LOC.

Never substitute fake runtime data for actual infrastructure status. Clearly label optional simulation environments and keep them separate from production runtime operations.

## 13. Final deliverables

Deliver:

1. Complete integrated web application.
2. More than 500,000 verified meaningful source code lines.
3. Complete project ZIP file.
4. Module-wise LOC report.
5. Overall LOC verification report.
6. Architecture flowcharts.
7. Database schema and ER diagrams.
8. Custom IaC language documentation.
9. Compiler architecture documentation.
10. Threat model and security architecture.
11. Installation and local deployment guide.
12. VS Code execution instructions.
13. GitHub module-wise commit instructions.
14. Dependency lock files.
15. Test execution report.
16. Security validation report.
17. Known limitations and supported environments.
18. Sample infrastructure configurations.

## 14. Final execution instruction

Begin by creating the complete system architecture, threat model, module interfaces, database schema and development manifest.

Then implement the actual application module by module.

Do not stop after generating a blueprint, sample code or frontend prototype.

Continue development across persistent coding sessions until the functional acceptance criteria and measured 500,000+ LOC target are achieved.

Do not falsely claim completion, successful tests, infrastructure provisioning or LOC compliance.

Package the final verified application into a single ZIP file only after completing the required implementation and validation.