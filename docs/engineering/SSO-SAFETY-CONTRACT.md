# Clovel / Clinify SSO Safety Contract

This is the authoritative repository-level contract for Clinify/Clovel SSO.
SSO safety must not depend on ChatGPT memory, browser state, or human memory.

## 1. One architecture

Local development and production use the same SSO implementation.
Environment differences belong in configuration.

Local control site:
`clinify.localhost`

Local control URL:
`http://clinify.localhost`

Production technical control-site identity:
`clinify.salniz.com`

Production public control URL:
`https://clovel.salniz.com`

`clinify.salniz.com` is a technical Frappe site identity. It must not become
the normal browser-facing public control URL.

## 2. Environment-owned SSO configuration

These values are configuration, not application constants:

- `CLINIFY_CONTROL_SITE`
- `CLINIFY_CONTROL_URL`

Production requires:

- `CLINIFY_CONTROL_SITE = clinify.salniz.com`
- `CLINIFY_CONTROL_URL = https://clovel.salniz.com`

SSO code must read these values from environment configuration.

The production public URL must never be hard-coded into SSO logic.

Tenant provisioning must inherit the configured control-plane values.

## 3. SSO-sensitive code

The following behavior is security-sensitive:

- login
- handoff
- tenant authentication
- session creation/binding
- logout
- control/tenant routing
- control-plane configuration
- tenant provisioning configuration

Changes to SSO-sensitive code require the SSO regression tests before release.

Do not modify `clinify/saas/sso.py` merely for normal product development.

## 4. Required authentication flow

The required production flow is:

Clovel Login
    ->
Secure Tenant Handoff
    ->
Tenant Application
    ->
One-Click Logout
    ->
Clovel Login Page
    ->
Fresh Login

Tenant logout must terminate the tenant session and return through the
configured public control URL. It must not leave an authenticated control
session active in the browser.

## 5. Regression baseline

The required local regression suites are:

- tenant configuration tests
- SSO regression tests

Known-good baseline:

- Tenant configuration: 9/9
- SSO: 17/17
- Total: 26/26

An SSO-sensitive change must not be released when these tests fail.

## 6. Production deployment protection

Production site configuration is environment-owned and must not be overwritten
by Git deployment.

Production deployment must verify:

1. expected repository
2. expected branch
3. production SSO configuration
4. preservation of production-only files
5. successful regression tests
6. successful production SSO smoke test

The production smoke test is:

Clovel Login
    ->
Tenant Handoff
    ->
Tenant Application
    ->
Logout
    ->
Clovel Login
    ->
Fresh Login

## 7. Git safety

Never use broad staging or destructive cleanup for production deployment.

Do not use:

- `git add .`
- `git commit -a`
- `git reset --hard`

when production-only files or unrelated development work may exist.

Stage explicitly approved files only.

Do not delete untracked backup, diagnostic, staging, or compatibility files
merely to make a working tree clean.

## 8. Authority

The enforcement hierarchy is:

Architecture
    ->
Environment Configuration
    ->
Automated Tests
    ->
Deployment Validation
    ->
Production Smoke Test

ChatGPT conversation history is not an architectural dependency.

Human memory is not an architectural dependency.

Browser state is not an architectural dependency.

Any intentional change to this contract or to the SSO baseline is a
controlled engineering change.
