# 26 · Development Governance

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](25-metrics-observability.md) · [Next](27-ai-development-guidelines.md)

[CI](../../.github/workflows/ci.yml) runs on push and pull request. [Release](../../.github/workflows/release.yml) is manually dispatched on main in the release environment. The diagram separates automation from the proposed human promotion step.

```mermaid
flowchart LR
  Change[Branch change] --> CI[Push or pull request]
  CI --> D[Django checks and tests]
  D --> F[Frontend checks and build]
  F --> T[Compose smoke and tests]
  T -. Review .-> A[Approved revision]
  A -. Manual dispatch .-> R[Publish revision images]
  R -. Operator action .-> H[Deploy and verify]
```

**Observed release mechanism.** The release workflow publishes backend and frontend images to GHCR using commit tags. [deploy.sh](../../scripts/deploy.sh) checks TLS files and a 40-character revision, validates configuration, pulls images, backs up an existing running database and starts the release stack. The workflow does not establish automatic production promotion.

**Recommended working agreement.** Branch from an identified base, keep changes focused and use descriptive commit subjects. Include scope, evidence, migration impact, documentation changes and recovery procedure in reviews. Obtain approval before merge or deployment. Branch protection and mandatory reviewer settings were not audited.

Use Git SHA for traceability. Keep documentation edition, package versions and deployed revision distinct. No semantic release policy was established from local tags. Define compatibility and deprecation windows before removing an endpoint.
