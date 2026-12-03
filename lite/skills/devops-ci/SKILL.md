---
name: devops-ci
description: 'Dockerfiles, CI/CD pipelines, deployments and rollbacks. Use to write or harden a Dockerfile or pipeline, or fix a failing workflow.'
---

> **Lite edition:** steps that run a bundled script (a `scripts/` or `templates/` path) need the full Senior Developer Arsenal. Here, do that step by hand or skip it and say so.

<!-- routing (read by the skill router, not loaded into the skill listing): CI/CD and containers. Use to write or harden a Dockerfile, build or speed up a pipeline, plan a deployment, or fix a failing workflow. Triggers: "Dockerfile", "GitHub Actions", "CI pipeline", "deploy strategy", "rollback", /devops-ci. Not for version bumps and release notes (use git-release) or latency profiling (use perf-audit). -->

# DevOps, CI/CD & Containerisation Procedure

This skill guides the agent through building hardened container images, fast and least-privilege CI pipelines, and deployments that can be verified and rolled back.

---

## 1. When to Use This Skill

Activate this skill when:
- Writing or hardening a Dockerfile, or shrinking and securing an existing image.
- Creating, speeding up, or debugging a GitHub Actions workflow.
- Choosing a deploy strategy (rolling, blue/green, canary) or writing a rollback plan.
- Adding health checks, graceful shutdown, or environment-driven configuration.
- The user runs the `/devops-ci` slash command.

*Boundary*: For semantic version bumps, tags, and changelogs, use `git-release`. For slow queries or runtime latency inside the application, use `perf-audit`. For waiting on a run and classifying its failure, use `ci-wait`. For changes to live shared infrastructure, use `shared-infra-changes`.

---

## 2. Step-by-Step Execution Runbook

### Step 1: Inventory the Delivery Path
1. Read the existing Dockerfile, `.dockerignore`, workflow files, and deployment manifests before proposing changes.
2. Record: runtime and version, build command, test command, exposed port, required environment variables, deploy target.
3. Identify what currently breaks the build/release/run separation (secrets baked into images, config files per environment in the image).

### Step 2: Build a Hardened Image
Consult: [Dockerfile Hardening & Health Probes](./references/dockerfile-hardening.md)
1. Multi-stage build: SDK/toolchain stage, minimal runtime stage containing only the published output.
2. Order layers for cache reuse: copy lockfiles, install dependencies, then copy source.
3. Run as a non-root user, use exec-form `CMD`, add a health check, pin the base image.
4. Pass build-time credentials with BuildKit secret mounts; never with `ARG` or `ENV`.
5. Scan the image and its host with any installed tool: [Optional Host and TLS Checks](./references/host-hardening-tooling.md).

### Step 3: Design the Pipeline
Consult: [Pipeline & Deployment Reference](./references/pipeline-and-deploy.md)
1. Stages in order: lint and typecheck, unit tests, integration tests, build image, scan image, push, deploy.
2. Set top-level `permissions: contents: read` and widen per job only where needed.
3. Cache dependencies keyed on the lockfile hash; cache image layers with the `gha` cache backend.
4. Add `concurrency` to cancel superseded pull request runs and `timeout-minutes` on every job.
5. Build the image once, tag it with the commit SHA, and promote that same artifact through environments.
6. Make one aggregate job the only required check, so jobs can be added, split, or sharded without editing branch protection. Never cancel a run on a protected branch.
7. Pull base images through a registry mirror or an authenticated login so rate limits do not fail the build.

### Step 4: Secrets & Configuration
1. Prefer OIDC federation to the cloud provider over long-lived keys; scope remaining secrets to environments with required reviewers.
2. Never interpolate untrusted event fields into `run:` scripts; pass them through `env:`.
3. All configuration comes from environment variables validated at startup; the process fails fast on a missing value.

### Step 5: Deploy, Verify, Roll Back
1. Choose the strategy by blast radius and cost; define the automated promotion gate (error rate, latency, readiness).
2. Require readiness and liveness endpoints plus graceful `SIGTERM` handling before any zero-downtime strategy.
3. Schema changes follow expand/contract so the previous application version still runs after a rollback.
4. Write the rollback command and its trigger condition into the plan before the first deploy.

- **Owned Worktrees**: A disk clean-up never removes a worktree another job owns, detached or not; it checks the owner first, and its report lists each removed worktree with no owning job. A scheduled job re-creates its worktree when it is missing instead of failing.
- **Forge 404**: A clean-up that cannot read a branch on the forge reports a 404 as `gone on the forge`, and `READ FAILED` with the status code only for other errors.

---

## 3. Verification Protocol

```bash
hadolint Dockerfile                                    # Dockerfile lint
docker build -t app:ci .                               # image builds from a clean context
docker run --rm app:ci id -u                           # must not print 0 (skip for shell-less images)
trivy image --severity HIGH,CRITICAL --exit-code 1 --ignore-unfixed app:ci
actionlint                                             # workflow syntax and expression check
python3 scripts/download_retry_check.py                # exit 1: a CI download has no retry
```

`scripts/download_retry_check.py [PATH ...]` reads the `run:` text of workflow files (default `.github/workflows`, plus `ci/`, `tools/ci/`, `scripts/ci/`) and CI shell, JS and Python scripts. It reports each HTTP-client download (`-O`, `-o`, `-L`, or piped to a shell or tar) without `--retry N` (N at least 2) and each `wget` (not `--spider`) with `--tries=1` or `-t 1` (wget tries 20 times by default, so a plain `wget` is fine), as `path:line: <client> needs --retry N`; in shell text a command inside a loop that reruns it (`until`, `while` but not `while read`, or `for` whose command does not use the loop variable) counts as retried; output-discarding probes and `wget -t 0` (unlimited) are not reported; folder scans skip `.git`, `node_modules` and similar. Exit 0 none, 1 findings, 2 bad input. One failed CDN fetch must not turn a run red.

Report findings in a compact table:

| Area | Finding | Risk | Severity | Fix |
| :--- | :--- | :--- | :---: | :--- |
| Dockerfile | Runs as root, single stage with SDK | Larger attack surface, 1.2 GB image | `[Blocker]` | Multi-stage build, `USER` non-root |
| Workflow | `permissions` unset, actions on mutable tags | Token over-privilege, supply-chain risk | `[Security]` | `contents: read`, pin to commit SHA |

---

## 4. ⚡ Token-Saving Execution Rule

- **Surgical Diffs**: Output only the changed Dockerfile instructions or workflow keys, never whole unchanged files.
- **Logs**: When debugging a failed run, quote only the failing step and its first error lines.
- **Ranked Output**: Order recommendations by risk removed and minutes saved per pipeline run.
