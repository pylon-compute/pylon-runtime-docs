# Security Policy

## Supported Versions

This repository publishes reference architecture documents, OpenShift deployment
manifests, and the OpenAPI 3.1 gateway contract for Pylon Compute runtime
deployments.

| Track | Status | Security Fixes |
| --- | --- | --- |
| `1.x` | Active | Supported |
| `< 1.0` | Unsupported | Not maintained |

## Reporting a Vulnerability

Do not open public GitHub issues for suspected security vulnerabilities,
exposed credentials, manifest privilege-escalation paths, or disclosure-sensitive
deployment flaws.

Report suspected issues through one of the following private channels:

- GitHub Security Advisories: `https://github.com/pylon-compute/pylon-runtime-docs/security/advisories/new`
- Security contact email: `security@pyloncompute.us`

Include the following details when possible:

1. Affected file path, manifest resource, or OpenAPI endpoint specification.
2. Clear reproduction steps or a minimal sanitized manifest snippet.
3. Expected security invariant versus observed behavior.
4. Potential impact scope (privilege escalation, unintended network egress,
   authentication bypass, or documentation leading to insecure configuration).

## Response Targets

- Initial acknowledgment target: within 2 business days.
- Triage and severity assessment target: within 5 business days.
- Remediation or advisory publication target: coordinated with the reporter
  based on severity and whether downstream runtime releases are affected.

These timelines are operational targets and depend on report complexity.

## Scope

In scope for this repository:

- OpenShift / Kubernetes manifests in `deploy/openshift/`
- OpenAPI specifications in `openapi/`
- Security and hardening guidance in `docs/`
- CI workflow permissions and validation tests in `.github/` and `tests/`

Out of scope:

- Third-party hosting providers, partner portals, or public identity services
- Unsanitized customer clusters or private runtime environments (never include
  live credentials, internal IP addresses, or customer payloads in reports)

## Safe Harbor

Good-faith research limited to reviewing the public artifacts in this
repository or running local offline validation against them is welcomed. Do not
attempt unauthorized access against production endpoints or third-party systems.
