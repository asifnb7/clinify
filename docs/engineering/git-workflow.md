# Git Workflow

> Source control and deployment workflow.

---

# Branch Strategy

Main development branch:

```
reception-ux-phase1
```

Feature work is completed, tested and committed before deployment.

---

# Workflow

```
Architecture
        ↓
Implementation
        ↓
Testing
        ↓
Git Commit
        ↓
Git Push
        ↓
Production Deployment
```

---

# Rules

- Commit logical units of work.
- Test before committing.
- Do not commit temporary files.
- Keep commit messages descriptive.

---

# Production Deployment Safety Contract

Production deployment must preserve the Clovel control-plane configuration.

The production Frappe site identity is:

```text
CLINIFY_CONTROL_SITE = clinify.salniz.com
CLINIFY_CONTROL_URL  = https://clovel.salniz.com
```

Production rules:

- Production site configuration is environment-owned and must not be overwritten by Git deployment.
- Never hard-code the production public control URL into application code.
- Never use `git add .` or `git commit -a` when preparing a production deployment.
- Stage only explicitly approved application or documentation files.
- SSO-sensitive changes must pass the Clinify tenant-config and SSO regression tests before production deployment.
- A production deployment is incomplete until the production SSO smoke test succeeds.

## Required Production Deployment Sequence

```text
Production Configuration Preflight
        ↓
Backup Production Site Configuration
        ↓
Git Pull / Fast-Forward
        ↓
Bench Build
        ↓
Bench Migrate
        ↓
Restart
        ↓
Production SSO Smoke Test
```

The minimum production smoke test is:

```text
Clovel Login
    ↓
Secure Tenant Handoff
    ↓
Tenant Application
    ↓
One-Click Logout
    ↓
Clovel Login Page
    ↓
Fresh Login
```

A deployment is not considered successful until this flow completes successfully.

---

# Revision History

Maintained through Git.
