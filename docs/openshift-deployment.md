# OpenShift Deployment Guide

This guide covers non-privileged deployment of the Pylon Compute API Gateway
(`pylon-api-gateway`) on Red Hat Enterprise Linux (RHEL) 9.0-10.3 and Red Hat
OpenShift Container Platform (OCP) 4.12-4.22.

## Prerequisites

- OpenShift Container Platform 4.12 through 4.22 running on RHEL 9.0-10.3
  worker nodes (RHEL CoreOS nodes compatible with the targeted OCP release).
- `oc` CLI (4.12+) or `kubectl` with built-in Kustomize support.
- A dedicated project/namespace (examples below use `pylon-runtime`).
- Access to an internal or approved container registry hosting signed,
  digest-pinned `pylon-api-gateway` images built for non-root execution.
- Optional OpenShift Secrets created out-of-band for gateway authentication
  material (never store real keys in Git manifests).

## Compatibility and SCC Baseline

The manifests in [deploy/openshift/](../deploy/openshift/kustomization.yaml)
target the built-in OpenShift `restricted-v2` Security Context Constraint (SCC)
and Kubernetes Pod Security Standards `restricted` profile:

- **Arbitrary UID Support**: No fixed `runAsUser` or `fsGroup` is hardcoded so
  OpenShift can inject an UID/GID from the namespace's allocated range.
- **Non-Root Enforcement**: `runAsNonRoot: true` is set at both pod and
  container levels.
- **Privilege Restrictions**: `allowPrivilegeEscalation: false`,
  `readOnlyRootFilesystem: true`, `capabilities.drop: [ALL]`, and
  `seccompProfile.type: RuntimeDefault`.
- **Service Account Isolation**: `automountServiceAccountToken: false` avoids
  mounting unnecessary API server credentials inside the gateway pod.
- **Writable Ephemeral Paths**: Only `/tmp` and `/var/cache/pylon` are mounted
  as bounded `emptyDir` volumes; the container root filesystem stays read-only.
- **Unprivileged Ports**: HTTP serving uses `8080` and metrics scraping uses
  `9090`.

## Namespace Setup and Resource Quotas

Create the namespace and enforce Pod Security admission labels plus resource
ceilings before applying workloads:

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: pylon-runtime
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
---
apiVersion: v1
kind: ResourceQuota
metadata:
  name: pylon-runtime-quota
  namespace: pylon-runtime
spec:
  hard:
    pods: "20"
    requests.cpu: "8"
    requests.memory: 16Gi
    limits.cpu: "16"
    limits.memory: 32Gi
    requests.ephemeral-storage: 4Gi
    limits.ephemeral-storage: 8Gi
---
apiVersion: v1
kind: LimitRange
metadata:
  name: pylon-runtime-limits
  namespace: pylon-runtime
spec:
  limits:
    - type: Container
      default:
        cpu: 1000m
        memory: 1Gi
      defaultRequest:
        cpu: 250m
        memory: 256Mi
```

Adjust quota ceilings based on expected concurrency and replica count.

## Health Probes

The gateway container exposes two unauthenticated internal probe routes on port
`8080` (only `/healthz` is documented in the public OpenAPI spec; `/readyz` is
reserved for internal orchestrator gating):

| Probe | Path | Purpose | Defaults in Base Manifest |
| --- | --- | --- | --- |
| `startupProbe` | `/healthz` | Protects cold initialization before liveness checks activate. | `periodSeconds: 5`, `failureThreshold: 12` (up to 60s) |
| `readinessProbe` | `/readyz` | Removes the pod from Service endpoints if upstream state is degraded. | `periodSeconds: 10`, `timeoutSeconds: 3`, `failureThreshold: 3` |
| `livenessProbe` | `/healthz` | Restarts pods whose HTTP event loop stops responding. | `periodSeconds: 20`, `timeoutSeconds: 3`, `failureThreshold: 3` |

## Rendering and Deploying with Kustomize

Always inspect rendered manifests before applying them to a cluster:

```bash
oc kustomize deploy/openshift
```

Create a production overlay in your private configuration repository to pin the
image digest and supply environment-specific scheduler endpoints:

```yaml
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: pylon-runtime
resources:
  - ../base
images:
  - name: ghcr.io/pylon-compute/pylon-api-gateway
    newName: registry.example.org/pylon-compute/pylon-api-gateway
    digest: sha256:0000000000000000000000000000000000000000000000000000000000000000
```

Replace the placeholder digest with the verified SHA-256 digest published for
your approved release build. Validate server-side and deploy:

```bash
oc apply -k deploy/openshift --dry-run=server
oc apply -k deploy/openshift
oc -n pylon-runtime rollout status deployment/pylon-api-gateway --timeout=180s
```

To expose the API outside the cluster, terminate TLS 1.3 at an OpenShift
`Route` (`edge` or `reencrypt` termination) or an approved Ingress controller
pointing to Service `pylon-api-gateway` port `http` (`8080`). Keep metrics port
`9090` internal only.

## Rolling Upgrades and Rollback

The Deployment uses a zero-downtime `RollingUpdate` strategy:

- `maxUnavailable: 0`: Keeps the full replica count available during rollouts.
- `maxSurge: 1`: Starts one replacement pod and waits for `readinessProbe`
  success before draining an older pod.
- `preStop` delay (`5s`) plus `terminationGracePeriodSeconds: 45`: Allows
  Service endpoint updates to propagate so active requests finish cleanly.
- `topologySpreadConstraints`: Encourages spreading replicas across failure
  domains (`kubernetes.io/hostname`).

Upgrade procedure:

1. Update the pinned image digest in your private overlay.
2. Confirm staging validation passes (`dry-run=server`, smoke check against
   `/healthz`, and load verification).
3. Apply the overlay and watch rollout convergence:

```bash
oc -n pylon-runtime rollout status deployment/pylon-api-gateway --timeout=180s
```

Rollback procedure if error rates or probe failures rise:

```bash
oc -n pylon-runtime rollout history deployment/pylon-api-gateway
oc -n pylon-runtime rollout undo deployment/pylon-api-gateway
oc -n pylon-runtime rollout status deployment/pylon-api-gateway --timeout=180s
```

## Troubleshooting Checklist

- **Pod rejected by SCC admission**: Verify no overlay reintroduced
  `privileged: true`, host mounts, host ports, or a hardcoded UID outside the
  namespace range. Check `oc describe rs -n pylon-runtime`.
- **Read-only filesystem write errors**: Direct temporary files, caches, or
  buffers to `/tmp` or `/var/cache/pylon`. Do not disable
  `readOnlyRootFilesystem`.
- **Blocked scheduler calls**: Confirm the destination `pylon-scheduler` pod
  carries label `app.kubernetes.io/name: pylon-scheduler` and listens on TCP
  `8443`, matching [networkpolicy.yaml](../deploy/openshift/networkpolicy.yaml).
- **Readiness flaps during upgrades**: Inspect `/readyz` latency and confirm
  DNS resolution inside `openshift-dns` succeeds under load.

For security invariants behind these controls, see
[docs/security-model.md](security-model.md).
