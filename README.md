# pylon-runtime-docs

Public technical documentation, OpenShift deployment specifications, and
OpenAPI 3.1 gateway contracts for **Pylon Compute** enterprise AI compute
infrastructure.

> **Repository Scope**: This repository publishes B2B infrastructure
> documentation, non-privileged deployment manifests, an OpenAI-compatible HTTP
> gateway contract, and offline validation tests. It does not ship proprietary
> runtime source code, live cluster configurations, or customer data.

## Official References and Partner Listings

| Resource | Reference |
| --- | --- |
| Enterprise Platform | [https://pyloncompute.us](https://pyloncompute.us) |
| Red Hat Partner Connect (Org ID `#20913675`) | [Software Catalog Listing](https://catalog.redhat.com/en/software/applications/detail/6b168d5dcb9c2b9959e2d1fe) |
| Intel Partner Alliance (Partner ID `#30000036684`) | [Partner Showcase Listing](https://www.intel.com/content/www/us/en/partner/showcase/storefront/a5Scv000000AVybEAG/pylon-compute.html) |
| Official Verification Page | [https://pyloncompute.com/verify/](https://pyloncompute.com/verify/) |
| GitHub Organization | [https://github.com/pylon-compute](https://github.com/pylon-compute) |

Partner catalog listings identify Pylon Compute software and hardware
compatibility profiles published through the respective partner programs. They
do not imply joint ownership, equity investment, or custom warranties by those
vendors.

## Repository Layout

| Path | Description |
| --- | --- |
| [docs/architecture.md](docs/architecture.md) | Layered system architecture (Mermaid diagram), component boundaries, and request data flow |
| [docs/openshift-deployment.md](docs/openshift-deployment.md) | Non-privileged deployment, quotas, health probes, and rolling upgrades for RHEL 9.0-10.3 and OpenShift 4.12-4.22 |
| [docs/security-model.md](docs/security-model.md) | Zero-trust isolation, non-root runtime controls, read-only rootfs, NetworkPolicy design, and vulnerability disclosure |
| [deploy/openshift/](deploy/openshift/kustomization.yaml) | Reference Kustomize base: `Deployment`, `Service`, and `NetworkPolicy` |
| [openapi/pylon-inference-v1.yaml](openapi/pylon-inference-v1.yaml) | OpenAI-compatible inference gateway OpenAPI 3.1.0 specification |
| [SECURITY.md](SECURITY.md) | Private vulnerability reporting channels and target triage timelines |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Contribution rules, DCO expectations, and local checks |
| [tests/test_docs_and_manifests.py](tests/test_docs_and_manifests.py) | Offline validation suite for YAML, OpenAPI, security invariants, links, and hygiene |
| [LICENSE](LICENSE) | Apache License 2.0 |

## Platform Support Matrix

- **Host OS**: Red Hat Enterprise Linux (RHEL) 9.0 through 10.3
- **Orchestration**: Red Hat OpenShift Container Platform 4.12 through 4.22
- **Security Profile**: OpenShift `restricted-v2` SCC / Kubernetes Pod Security
  Standards `restricted`
- **Inference API Contract**: OpenAPI 3.1.0 (`/healthz`, `/v1/models`,
  `/v1/chat/completions`)

## Quick Verification

Run the offline validation suite locally with Python 3.11+ (`pyyaml` and
`pytest` required):

```bash
PYTHONDONTWRITEBYTECODE=1 pytest -q -p no:cacheprovider tests/test_docs_and_manifests.py
```

Render the OpenShift base manifests without applying them to a cluster:

```bash
oc kustomize deploy/openshift
# or with kubectl:
kubectl kustomize deploy/openshift
```

Before deploying to a cluster, review
[docs/openshift-deployment.md](docs/openshift-deployment.md) and replace the
placeholder image tag with an immutable digest from your approved registry.

## Open Source Attributions and Standards

This repository is licensed under the [Apache License 2.0](LICENSE). Selected
manifest structures, schema conventions, and hardening patterns were adapted
from publicly documented open specifications and permissive open-source
standards:

- **Kubernetes Pod Security Standards (`restricted`)** and **Kustomize**
  configuration conventions (Cloud Native Computing Foundation, Apache-2.0).
- **Red Hat OpenShift `restricted-v2` Security Context Constraints** public
  deployment guidance.
- **OpenAPI Specification 3.1.0** (OpenAPI Initiative, Apache-2.0).
- **PyYAML** (`MIT`) and **pytest** (`MIT`) for offline validation tests.
- **OpenAI-compatible Chat Completions HTTP schema convention** referenced
  solely for API interoperability; Pylon Compute is independent and not
  affiliated with OpenAI.

Documentation example addresses follow RFC 5737 (`192.0.2.0/24`,
`203.0.113.0/24`) or standard OpenShift pod CIDR notation (`10.128.0.0/14`).

## License

Copyright 2026 Pylon Compute Contributors. Licensed under the
[Apache License 2.0](LICENSE).
