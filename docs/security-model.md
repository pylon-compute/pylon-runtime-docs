# Security Model

This document defines the baseline security controls for Pylon Compute runtime
deployments described in this repository. It aligns with OpenShift
`restricted-v2` Security Context Constraints (SCC) and Kubernetes Pod Security
Standards (`restricted`).

## Zero-Trust Isolation Principles

1. **Least Privilege by Default**: Workloads run in dedicated namespaces with
   no cluster-admin bindings, no host namespaces (`hostNetwork`, `hostPID`,
   `hostIPC`), and `automountServiceAccountToken: false`.
2. **Control-Plane / Data-Plane Separation**: Public-facing gateway pods
   never mount accelerator device plugins, container sockets, or scheduler
   database credentials. All scheduling decisions pass over authenticated
   internal RPC (`TCP 8443`).
3. **Explicit Trust Boundaries**: Every external request is authenticated with
   short-lived bearer credentials before reaching scheduler resolution or model
   serving adapters.
4. **Tenant Boundaries**: Multi-tenant deployments isolate workloads by
   OpenShift namespace, ResourceQuota, NetworkPolicy, and per-tenant auth
   scopes rather than relying solely on application-level filtering.

## Container Runtime Hardening Matrix

| Control | Manifest Setting | Threat Mitigated |
| --- | --- | --- |
| Non-root user | `runAsNonRoot: true` (pod & container) | Limits blast radius of application bugs; prevents UID `0` container execution |
| Arbitrary UID compatibility | No hardcoded `runAsUser` | Lets OpenShift assign unique per-namespace UID ranges automatically |
| Privilege escalation block | `allowPrivilegeEscalation: false` | Blocks `setuid` / file-capability transitions inside the container |
| Capability drop | `capabilities.drop: [ALL]` | Removes unnecessary Linux kernel capabilities |
| Read-only root filesystem | `readOnlyRootFilesystem: true` | Stops runtime binary tampering and persistent drops inside the image layer |
| Bounded writable mounts | `emptyDir` with `sizeLimit` on `/tmp`, `/var/cache/pylon` | Prevents disk-exhaustion denial of service while keeping code read-only |
| Seccomp profile | `seccompProfile.type: RuntimeDefault` | Restricts risky Linux syscalls via the container runtime default profile |
| Unprivileged ports | `8080` (HTTP), `9090` (metrics) | Eliminates need for `NET_BIND_SERVICE` |

## NetworkPolicy Minimal Exposure

The reference policy in
[deploy/openshift/networkpolicy.yaml](../deploy/openshift/networkpolicy.yaml)
enforces explicit allow-lists for both `Ingress` and `Egress`:

- **Ingress allowed**:
  - TCP `8080` only from namespaces carrying the OpenShift ingress group label
    (`policy-group.network.openshift.io/ingress: ""`).
  - TCP `9090` only from cluster monitoring namespaces
    (`openshift.io/cluster-monitoring: "true"`).
- **Egress allowed**:
  - UDP/TCP `53` only to `openshift-dns` namespaces for service discovery.
  - TCP `8443` only to pods labeled `app.kubernetes.io/name: pylon-scheduler`
    within the configured namespace.
- **Denied implicitly**: All other lateral pod-to-pod traffic, arbitrary
  outbound internet egress, and access to cloud instance metadata endpoints
  (`169.254.169.254/32`).

When an enterprise deployment requires outbound access to an identity provider
or OpenTelemetry collector, add a narrow rule scoped to the exact destination
CIDR (for example, documentation placeholder `192.0.2.10/32` or
`203.0.113.20/32`) and port (`443`), rather than opening `0.0.0.0/0`.

For a defense-in-depth posture, operators should also pair `NetworkPolicy` with
a namespace-wide default-deny baseline if additional sidecar services share the
same namespace.

## Transport and Credential Management

- **External TLS**: Terminate TLS 1.3 at the OpenShift `Route` or ingress
  controller with modern cipher suites and automated certificate rotation.
- **Internal mTLS**: Enable mutual TLS (via OpenShift Service Mesh or cert-manager
  issued certificates) between `pylon-api-gateway`, `pylon-scheduler`, and
  `pylon-runtime-adapter`.
- **No Embedded Secrets**: Credentials, signing keys, and API keys must never
  be committed to Git, baked into container images, or printed in startup logs.
  Inject them via OpenShift `Secret` objects backed by an external KMS or
  secrets operator.
- **Log Redaction**: Application logs must strip `Authorization` headers,
  cookies, raw prompts, and response bodies by default, retaining only request
  identifiers, caller tenant IDs, status codes, and latency metrics.

## Supply Chain Security

Production rollouts should enforce these build-time and admission checks:

1. **Digest Pinning**: Reference container images by immutable SHA-256 digest
   rather than mutable tags (`:latest`).
2. **Signature Verification**: Sign release images and SBOMs with Sigstore /
   Cosign and enforce verification at admission time.
3. **SBOM Generation**: Publish SPDX or CycloneDX software bills of materials
   alongside every runtime release artifact.
4. **Continuous CVE Scanning**: Scan base RHEL/UBI layers and language
   dependencies prior to promotion; rebuild images promptly on critical OS
   advisories.
5. **Minimal CI Permissions**: Repository workflows declare
   `permissions: contents: read` so validation jobs cannot push commits or
   read deployment secrets.

## Auditability and Incident Response

- Collect Kubernetes/OpenShift audit logs for Secret reads, RBAC mutations, and
  SCC exceptions.
- Alert on unexpected `exec` sessions into running gateway pods, repeated `401`
  or `429` spikes, or sudden egress denials.
- Preserve immutable log snapshots for post-incident review according to your
  organization's retention policy.

## Vulnerability Disclosure

Suspected vulnerabilities in these manifests, OpenAPI specifications, or
security documents should be reported privately following
[SECURITY.md](../SECURITY.md). Do not file public GitHub issues containing
exploit payloads, real IP addresses, or sensitive cluster configurations.
