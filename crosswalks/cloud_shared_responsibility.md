# Cloud Shared Responsibility Matrix for ITGC & IPE Audits

## Scope and Reliance Principles

This matrix defines control ownership across **IaaS**, **PaaS**, and **SaaS** deployment models for financial reporting systems subject to **PCAOB AS 2201** (ICFR), **AICPA SOC 2** Trust Services Criteria, **ISO/IEC 27001:2022**, and **NIST SP 800-53 Rev. 5**.

- **Cloud Service Provider (CSP)-Inherited Controls**: Physical data center security, environmental controls, host hardware lifecycle, hypervisor isolation, and underlying storage media sanitization are operated by the CSP. The customer and external auditor do not test these controls directly; instead, reliance is established by obtaining and evaluating the CSP's **AICPA SOC 2** Type II report (covering the audit period or paired with a bridge letter) and mapping **Complementary User Entity Controls (CUECs)**.
- **Customer-Owned Controls & Mandatory CUECs**: Even when infrastructure is outsourced, the customer retains full responsibility for identity governance, logical access provisioning, key management configuration, change-management pipeline enforcement, and application-level data integrity. Failure to implement a mandatory CUEC invalidates reliance on the CSP's **AICPA SOC 2** Type II report for the affected control objective.

---

## Shared Responsibility Matrix by Cloud Service Model

| Control Domain | Control Layer / Activity | IaaS | PaaS | SaaS | Assurance Mechanism / Evidence Source |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Physical & Environmental** | Facility perimeter, badge access, CCTV, power/cooling, hardware destruction | **CSP** | **CSP** | **CSP** | **AICPA SOC 2** Type II report review & bridge letter |
| **Compute & Virtualization** | Hypervisor patching, host OS hardening (managed), virtualized compute isolation | **CSP** | **CSP** | **CSP** | **AICPA SOC 2** Type II report review |
| **Guest OS & Runtime** | Guest OS patching, SSH/RDP bastion restriction, endpoint agent telemetry | **Customer** | **CSP** | **CSP** | OS patch logs, SSM/bastion session logs (Customer) / **AICPA SOC 2** Type II (CSP) |
| **Network & Perimeter** | VPC/subnet segmentation, security groups, WAF rules, TLS termination config | **Customer** | **Shared** | **CSP** (Customer configures IP allowlists) | IaC state diffs, firewall rule exports, immutable flow logs |
| **Identity & Access (IAM / RBAC)** | SSO/IdP federation, MFA enforcement, RBAC role design, joiner/mover/leaver revocation, UAR | **Customer** | **Customer** | **Customer** | Immutable IdP/IAM audit logs, HRIS termination feeds, UAR sign-off records |
| **Encryption & Key Management (KMS)** | KMS customer-managed key (CMK) policy, key rotation schedule, separation of key admin vs. data admin | **Customer** | **Customer** | **Customer** (BYOK/config) / **CSP** | KMS policy JSON, rotation audit trail, IAM key-policy bindings |
| **Change Management & CI/CD** | Branch protections, mandatory peer PR review, Dev-to-Prod SoD enforcement, release approvals | **Customer** | **Customer** | **Customer** (config/extensions) | Git commit/PR logs, branch protection settings, CI/CD deployment ledger |
| **Database & Storage Operations** | Schema/DDL changes, backup policy config, **independent restore verification**, log immutability | **Customer** | **Shared** (CSP runs backups; Customer verifies restores) | **Shared** (CSP runs backups; Customer validates retention/exports) | Immutable backup/restore test logs, SHA-256 checksum tie-outs |
| **Audit Logging & IPE Integrity** | Log retention, WORM/immutable sink config, deterministic query parameters for audit extracts | **Customer** | **Customer** | **Customer** | Raw SQL/API extraction scripts, row-count & SHA-256 reconciliation |

---

## Mandatory Customer CUECs (Complementary User Entity Controls)

Reliance on a CSP's **AICPA SOC 2** Type II report requires the user entity to design, operate, and evidence the following mandatory CUECs:

1. **IAM Configuration & Root/Break-Glass Governance**
   - Disable or hardware-MFA-lock cloud root/tenant global admin accounts; route daily administration through federated SSO with least-privilege roles.
   - Maintain centralized identity lifecycle integration so HR termination events revoke cloud IAM sessions and API tokens within SLA.

2. **RBAC & Segregation of Duties (SoD)**
   - Enforce RBAC boundaries separating application developers, CI/CD pipeline approvers, database administrators, and security/audit log administrators.
   - Restrict production write/deploy permissions so no single identity can author code, approve its own pull request, and execute production deployment.

3. **KMS Key Rotation & Cryptographic Governance**
   - Configure automated annual (or policy-defined) rotation for customer-managed KMS keys protecting financial databases, object storage, and audit log buckets.
   - Segregate `kms:CreateKey`/`kms:PutKeyPolicy` privileges from application service roles that hold `kms:Decrypt` access.

4. **CI/CD Branch Protections & Deployment Gates**
   - Enable protected main/release branches requiring >= 1 independent reviewer approval, dismissal of stale approvals on new commits, and status-check passing before merge.
   - Block direct console or ad-hoc CLI deployments to production outside tracked CI/CD pipelines; log all emergency break-glass changes for retrospective review.

5. **Database Restore Verification & Backup Integrity**
   - CSP-managed automated snapshots satisfy availability infrastructure only; the customer must execute and document periodic test restores to an isolated non-production environment.
   - Verify row counts, schema completeness, and cryptographic checksums (`SHA-256`) on restored datasets to prove recoverability and IPE integrity.

---

## Layer-Specific Practitioner Testing Guidance

### IaaS (Infrastructure as a Service)
- **CSP Reliance Scope**: Physical data center, hardware lifecycle, hypervisor layer (**AICPA SOC 2** Type II).
- **Customer Test Scope**: Guest OS patching, local OS user accounts, database engine configuration, IAM/RBAC, KMS policies, CI/CD pipelines, backup/restore testing, and immutable log sinks.

### PaaS (Platform as a Service)
- **CSP Reliance Scope**: Physical facilities, hypervisor, host/managed OS patching, managed database engine uptime (**AICPA SOC 2** Type II).
- **Customer Test Scope**: Cloud IAM/RBAC roles, database user entitlements, TLS/network access policies, KMS key policies, CI/CD release gates, application-level change logs, and periodic DB restore verification.

### SaaS (Software as a Service)
- **CSP Reliance Scope**: Physical facilities, infrastructure, underlying OS/database administration, application core code releases (**AICPA SOC 2** Type II).
- **Customer Test Scope**: Tenant SSO/MFA configuration, application RBAC & SoD rulesets, user provisioning/deprovisioning, periodic UARs, tenant configuration change logs, and completeness/accuracy (IPE) of audit exports extracted from the SaaS tenant.

---

## Evidence Reliability Rules for Cloud-Hosted IPE

- **Preferred Evidence (`IMMUTABLE_SYSTEM_LOG`)**: Direct extraction from immutable cloud audit trails (e.g., append-only database audit tables, WORM object storage logs, signed CI/CD ledgers) accompanied by exact query parameters, UTC-normalized cutoffs, and `SHA-256` checksum tie-outs.
- **Rejected Evidence (`MANUAL_SCREENSHOT_CSV`)**: Unverified console screenshots, manually filtered spreadsheets, or ad-hoc CSV exports lacking query provenance and checksum parity fail **PCAOB AS 1105** IPE reliability requirements and must be rejected pending authoritative re-extraction.
