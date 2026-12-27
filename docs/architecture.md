# Pylon Compute Runtime Architecture

This document describes the layered reference architecture for Pylon Compute
enterprise AI inference clusters deployed on Red Hat Enterprise Linux (RHEL)
9.0-10.3 and OpenShift Container Platform 4.12-4.22.

## Layered System Overview

```mermaid
flowchart TB
  subgraph Clients["Enterprise Clients"]
    APP["Enterprise Apps and Internal Services"]
    OBS["Cluster Monitoring / Prometheus"]
  end

  subgraph Edge["Ingress Layer"]
    GW["API Gateway (pylon-api-gateway)"]
  end

  subgraph Control["Control Plane"]
    SCH["Compute Scheduler (pylon-scheduler)"]
    POL["Policy and Quota Engine"]
  end

  subgraph Workers["Compute Nodes (RHEL 9.0-10.3)"]
    NA["Node Agent (pylon-node-agent)"]
    RA["Runtime Adapter (pylon-runtime-adapter)"]
    ENG["Model Serving Engine Process"]
  end

  APP -->|"HTTPS TLS 1.3 (OpenAPI 3.1)"| GW
  OBS -->|"GET /metrics (TCP 9090)"| GW
  GW -->|"gRPC / HTTPS (TCP 8443)"| SCH
  SCH --- POL
  SCH -->|"Placement Lease and Drain Signals"| NA
  NA -->|"Lifecycle Hooks (Local UDS)"| RA
  RA -->|"Process Supervision and Health"| ENG
  GW -->|"Streamed Inference Request (mTLS)"| RA
  NA -->|"Device Telemetry and Lease Renewal"| SCH
```

## Core Component Responsibilities

| Component | Layer | Primary Responsibilities | Key Interfaces |
| --- | --- | --- | --- |
| **API Gateway** (`pylon-api-gateway`) | Edge / Ingress | Terminates application requests, enforces bearer credential validation and per-tenant rate limits, validates OpenAPI 3.1 payloads, proxies synchronous JSON or Server-Sent Events (SSE) streams, and emits structured access logs and Prometheus metrics. | HTTP `8080` (`/v1/models`, `/v1/chat/completions`, `/healthz`, `/readyz`), Metrics `9090` |
| **Compute Scheduler** (`pylon-scheduler`) | Control Plane | Maintains cluster capacity state, enforces namespace fairness and ResourceQuota limits, performs topology-aware placement across tensor-parallel or pipeline-parallel worker groups, and triggers health-aware eviction when nodes degrade. | Internal TLS `8443` |
| **Node Agent** (`pylon-node-agent`) | Node Daemon | Reports CPU, host memory, interconnect, and accelerator inventory; renews worker leases; translates scheduler placement and drain directives into local lifecycle actions; enforces cgroup and read-only path boundaries. | Outbound TLS `8443` to Scheduler, local Unix domain socket to Adapter |
| **Runtime Adapter** (`pylon-runtime-adapter`) | Worker Sidecar / Wrapper | Abstracts engine-specific startup flags, weight verification, warm-up readiness gates, request queueing, and graceful drain hooks so inference engines can be upgraded without changing gateway contracts. | Internal mTLS inference port, local Unix domain socket |

## Request Data Flows

### Synchronous and Streaming Inference

```mermaid
sequenceDiagram
  autonumber
  participant C as Client Application
  participant G as API Gateway
  participant S as Compute Scheduler
  participant R as Runtime Adapter
  participant E as Serving Engine

  C->>G: POST /v1/chat/completions (Bearer credential)
  G->>G: Validate schema, caller quota, and payload limits
  G->>S: Resolve healthy worker endpoint for requested model
  S-->>G: Lease handle and target adapter address
  G->>R: Forward inference request over mTLS
  R->>E: Dispatch batch/slot execution
  alt stream = false
    E-->>R: Final completion payload and usage counts
    R-->>G: Aggregated JSON response
    G-->>C: 200 OK (application/json)
  else stream = true
    loop Incremental chunks
      E-->>R: Partial output delta
      R-->>G: SSE data frame
      G-->>C: text/event-stream chunk
    end
    G-->>C: data: [DONE]
  end
```

### Health, Drain, and Failover Flow

1. **Startup**: The Runtime Adapter reports unready until model weights pass
   integrity checks and the serving engine completes its warm-up probe.
2. **Steady State**: The Node Agent sends periodic heartbeats and hardware
   telemetry to the Compute Scheduler. If a worker misses lease renewals, the
   Scheduler removes it from active routing tables before terminating pods.
3. **Graceful Drain**: During rolling upgrades, the pod receives `SIGTERM`
   after a short `preStop` delay so load balancers stop sending new requests
   while in-flight completions finish within `terminationGracePeriodSeconds`.
4. **Isolation on Failure**: A worker fault stays bounded to its pod and
   namespace; the API Gateway returns `503 Service Unavailable` with a
   retryable error envelope when no healthy replicas remain for a model.

## Observability and Telemetry

- **Structured Logs**: JSON logs written to `stdout` and `stderr` with request
  IDs, route templates, latency breakdowns, and HTTP status codes. Prompt text
  and authorization headers are omitted by default.
- **Metrics**: Exposed on dedicated non-privileged port `9090` for cluster
  monitoring scrapers, covering request throughput, time-to-first-chunk,
  queue depth, scheduler placement latency, and error budgets.
- **Probes**: Internal `/healthz` (liveness) verifies event-loop progress;
  `/readyz` (readiness) verifies configuration load and upstream scheduler
  reachability before accepting traffic.

## Boundary With Public Artifacts

This repository publishes the API Gateway deployment base
([deploy/openshift/](../deploy/openshift/kustomization.yaml)) and public HTTP
contract ([openapi/pylon-inference-v1.yaml](../openapi/pylon-inference-v1.yaml)).
Proprietary scheduler internals, accelerator drivers, and customer model
weights live outside this repository and are deployed separately per customer
security policy.

For hardening details, see [docs/security-model.md](security-model.md). For
cluster rollout instructions, see
[docs/openshift-deployment.md](openshift-deployment.md).
