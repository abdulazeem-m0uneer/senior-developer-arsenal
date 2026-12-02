---
name: security-audit
description: 'Security audit of existing code: OWASP Top 10, injection, IDOR, secrets, SSRF. Use for a vulnerability hunt or pre-release hardening.'
---

> **Lite edition:** steps that run a bundled script (a `scripts/` or `templates/` path) need the full Senior Developer Arsenal. Here, do that step by hand or skip it and say so.

<!-- routing (read by the skill router, not loaded into the skill listing): Application security audit of existing code: OWASP Top 10, injection, authn/authz (IDOR/BOLA), secrets, SSRF. Use for a security audit, vulnerability hunt or pre-release hardening pass. Triggers: "security audit", "find vulnerabilities", "OWASP", "check for IDOR", /security-audit. Not for design-time threats (use threat-model), personal data (use data-privacy) or general PR review (use code-review). -->

# Application Security Audit Procedure

This skill guides the agent through a source-to-sink security audit of Node.js/TypeScript, C#/.NET, Python, and SQL codebases, producing CVSS-rated findings with hardened remediation code.

---

## 1. When to Use This Skill

Activate this skill when:
- Auditing a service, module, or endpoint set for exploitable vulnerabilities before release or after an incident.
- Hunting a specific class of flaw: injection, IDOR/BOLA, SSRF, unsafe deserialization, weak token handling, leaked secrets.
- Assessing third-party dependency and supply-chain exposure.
- The user runs the `/security-audit` slash command or asks for a threat or vulnerability review.

*Boundary*: For a general diff review where security is one dimension among correctness, performance, and architecture, use `code-review`. For latency or resource profiling, use `perf-audit`. For tracing personal data to logs, exports, and outside services, use `data-privacy`. For money flows, use `payments-integrity`.

---

## 2. Step-by-Step Execution Runbook

### Step 1: Map the Attack Surface
1. Enumerate every entry point: HTTP routes, GraphQL resolvers, queue consumers, webhooks, scheduled jobs, file uploads, CLI arguments.
2. For each entry point record: authentication requirement, authorization rule, and which inputs are attacker-controlled (body, query, headers, path, uploaded files, URLs to fetch).
3. Mark trust boundaries: public internet, tenant-to-tenant, service-to-service, admin plane.

### Step 2: Sweep for Dangerous Sinks
Use your search tool with the patterns in [Vulnerability Patterns by Language](./references/vulnerability-patterns.md), then trace each hit back to its source:
- **Injection**: string-built SQL, shell execution, dynamic evaluation, template rendering, ReDoS-prone regex on user input.
- **Deserialization & Parsing**: `pickle`, `BinaryFormatter`, polymorphic JSON type handling, unsafe YAML loaders, XML with DTDs enabled.
- **SSRF & Path Traversal**: outbound requests or file paths built from request data without an allow-list.
- Report a sink only when attacker-controlled data reaches it without validation or encoding; otherwise note it as hardening.
- Installed scanners can speed this sweep: [Optional Scanners](./references/scanner-tooling.md).

### Step 3: Authentication, Authorization & Session Review
1. **BOLA / IDOR**: every lookup by ID must also filter on tenant ID or owner ID taken from the verified session, never from the request body.
2. **Tokens**: JWT signature algorithm pinned, `exp`, `aud`, and `iss` validated; refresh tokens rotated and revocable.
3. **Cookies**: `HttpOnly`, `Secure`, `SameSite=Lax` or `Strict`; state-changing routes protected against CSRF.
4. **Comparisons**: secrets, signatures, and reset tokens compared with `crypto.timingSafeEqual`, `CryptographicOperations.FixedTimeEquals`, or `hmac.compare_digest`.
5. **Data exposure**: response DTOs strip password hashes, salts, internal flags; logs never contain PII, tokens, or raw secrets.

### Step 4: Secrets & Supply Chain
```bash
gitleaks detect --source . --redact                        # secrets in git history
npm audit --omit=dev                                       # Node.js advisories
dotnet list package --vulnerable --include-transitive      # NuGet advisories
pip-audit -r requirements.txt                              # Python advisories
```
Confirm lockfiles are committed, installs are reproducible (`npm ci`, `dotnet restore --locked-mode`, `pip install --require-hashes`), and no install script pulls unpinned remote code.

### Step 4b: Agent Configuration
Consult: [Agent Config Rules](./references/agent-config-rules.md)
1. Run `python3 <skill-dir>/scripts/agent_config_scan.py [--user] <repo>` (exit 1 on a high finding, 0 otherwise, 2 usage error). `--user` adds the home-directory configs; ask before scanning them for someone else.
2. It covers hooks, MCP servers, permissions and settings for Claude Code, Codex, Cursor, Gemini CLI and VS Code: remote code piped into a shell, plaintext secrets (named by key, never printed), bypass defaults, broad allow rules, unpinned or plain-HTTP MCP servers, and hooks in temp paths.
3. Done when every high finding is fixed and every medium one is fixed or listed with its reason.

### Step 5: Rate and Report
Score each finding and fill the report using the [Audit Checklist & Severity Rubric](./references/audit-checklist.md). Every finding needs: attack vector, preconditions, impact, and a surgical fix.

---

## 3. Verification Protocol

Before delivering the report:
1. Each finding has a concrete source-to-sink path (`file:line` of the input and of the sink) and a plausible exploit request or payload.
2. Each proposed fix was checked against the existing tests (`npm test`, `dotnet test`, or `pytest`) and the scanners in Step 4 were re-run.
3. Output the findings table, ordered by CVSS descending:

| CVSS | Vulnerability | Location | Fix |
| :---: | :--- | :--- | :--- |
| 9.1 Critical | SQL injection via interpolated `FromSqlRaw` | `src/Orders/OrderRepository.cs:42` | Switch to `FromSqlInterpolated` |
| 7.5 High | IDOR: invoice fetched by ID without tenant filter | `src/invoices/invoice.service.ts:88` | Add `tenantId` from session to the `WHERE` clause |

---

## 4. ⚡ Token-Saving Execution Rule

- **Findings, Not Reasoning**: A reviewer brief asks for findings only (severity, file:line, issue, fix), never for the reviewer's reasoning or thinking: such a request can end the run in a model safeguard stop.
- **Zero Fluff**: Start directly with the vulnerability table; no audit introduction.
- **Surgical Remediations**: Provide 2-5 line fixes only. Never reprint unchanged files.
- **Targeted Reads**: Open only the files your search tool flagged, at the flagged lines.
