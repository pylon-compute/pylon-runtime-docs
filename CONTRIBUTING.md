# Contributing to pylon-runtime-docs

Thank you for contributing to the public technical documentation and OpenShift
deployment specifications for Pylon Compute.

## Scope of Contributions

This repository contains documentation, declarative deployment manifests,
OpenAPI contracts, and offline validation tests only. Do not submit:

- Proprietary runtime source code or internal cluster inventories
- Live API credentials, private keys, TLS certificates, or customer data
- Real infrastructure IP addresses or local workstation filesystem paths
- Non-public business, billing, or commercial terms

## Contribution Workflow

1. Fork or branch from `main` using a descriptive branch name (for example,
   `docs/update-probe-thresholds` or `fix/networkpolicy-egress-port`).
2. Keep changes focused and minimal: one logical change per pull request.
3. Follow Conventional Commit prefixes (`docs:`, `feat:`, `fix:`, `test:`,
   `chore:`).
4. Run the local verification suite before opening a pull request.
5. Confirm that your contribution complies with the Apache License 2.0
   (`LICENSE`) and the Developer Certificate of Origin (DCO).

## Style and Repository Constraints

- Write documentation in clear, concise, technical English.
- Keep every tracked text file at or below 600 lines. Split large guides into
  focused topic files under `docs/`.
- Use RFC 5737 documentation IP ranges (`192.0.2.0/24`, `203.0.113.0/24`) or
  standard cluster CIDR placeholders (`10.128.0.0/14`) in examples.
- Maintain OpenShift `restricted-v2` compatibility for all manifests under
  `deploy/openshift/`: `runAsNonRoot: true`, `allowPrivilegeEscalation: false`,
  `readOnlyRootFilesystem: true`, `capabilities.drop: [ALL]`, and
  `seccompProfile.type: RuntimeDefault`.
- Preserve upstream attribution and license notices whenever adapting public
  Apache-2.0 or MIT specifications.

## Local Validation

Install the pinned test dependencies (wheels only) and run the offline test
suite:

```bash
python3 -m pip install --only-binary=:all: pyyaml==6.0.3 pytest==9.1.1
PYTHONDONTWRITEBYTECODE=1 pytest -q -p no:cacheprovider tests/test_docs_and_manifests.py
```

The suite validates YAML syntax, OpenAPI 3.1 contract structure and `$ref`
integrity, OpenShift security fields, internal Markdown links, maximum line
counts, and prohibited content patterns.

## Developer Certificate of Origin

By submitting a pull request, you certify that you authored the contribution or
have the right to submit it under the Apache License 2.0, matching the terms of
the [Developer Certificate of Origin](https://developercertificate.org/) v1.1.
Sign off commits with `git commit -s` when practical.

## Reporting Security Issues

Do not submit security flaws as public pull requests or issues. Follow
[SECURITY.md](SECURITY.md).
