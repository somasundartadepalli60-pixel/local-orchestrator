# Local Infrastructure Orchestrator v4

Local browser-based simulation prototype. Python 3.10+; no external packages or API keys.

Run `python run.py` from this folder. Enter a new administrator password (12–128 characters) on first startup. Open http://127.0.0.1:8000 and log in with that password. Use the editor to preview and apply simulated configurations. Network topology and audit history are available after login. Run `python -m unittest discover -v` to test.

Optional TLS: supply your own locally trusted certificate and private key using `python run.py --cert cert.pem --key key.pem`, then open https://localhost:8000. Never expose the development server to a network. Protect the local database with OS permissions.

Example:
```
network private cidr=10.0.0.0/24
microvm web cpu=2 ram=4 depends=private
container app cpu=1 ram=2 depends=private,web
```

Limitations: single administrator; no MFA, RBAC, login throttling, encrypted secret vault, real hypervisor or container execution, or actual network enforcement. Audit hashes detect simple edits, not privileged rewrites. HTTP mode is not encrypted. Browser and TLS integration have not been verified. This is not production-grade security. The 75,000–100,000 LOC target is not achieved.

## V5 additions
Validated named configuration drafts, draft loading/deletion, dependency depth and transitive impact inspection, and static security findings. These are available in the same browser interface. Simulation only; no real workload isolation or native execution. The 50,000-line target is not achieved. See LOC.txt and TEST_REPORT.txt. Browser and TLS tests have not been run.

## V6 additions and limitations
Block syntax supports network, microvm, container, server and storage declarations with cpu, ram, cidr, network and depends_on properties. Example:

```
network "private" { cidr="10.0.0.0/24" }
container "app" { cpu=2 ram=4 network=network.private }
```

Preview before applying; approvals expire after five minutes and are bound to the resource digest and current revision. Rollback remains a separate legacy operation. Host diagnostics only inspect capabilities and never provision native workloads. This is not a production release. FastAPI migration, Argon2id, RBAC, native agent, real isolation, secrets, full language, and browser/TLS verification remain incomplete. The supplied master specification is retained for traceability. LOC_REPORT.json is an estimate (not cloc-verified); JS/CSS/HTML comment handling and duplicate analysis are not implemented.

## V7 revision
Adds configuration drift comparison against saved simulation state. The revised minimum is 70,000 meaningful lines, not achieved. Native runtime, FastAPI migration, full browser tests and production security remain incomplete. See LOC_REPORT.json and TEST_REPORT.txt.

## V8 additions

Capacity scheduling previews dependency-ordered waves and rejects workloads that exceed cumulative capacity. Packet policy evaluation uses explicit CIDR network membership and ordered rules with default deny; it does not enforce host firewall rules. Subnet capacity supports IPv4 and IPv6. Revision comparison and export are read-only. Login failures now trigger persistent exponential throttling (single local administrator).

Run `python -m unittest discover -v` for tests and `python loc_report.py` for estimated source counts. V8 remains a local simulation prototype, not a production orchestrator. No native runtime, FastAPI migration, browser end-to-end verification or real workload isolation has been completed. The 70,000 meaningful LOC target remains unmet. The LOC estimator is not an independent cloc verification.
