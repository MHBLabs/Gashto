# 09 · Infrastructure

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](08-repository-structure.md) · [Next](10-database-architecture.md)

## Local topology

```mermaid
flowchart TB
  Host[Loopback 8088] --> Front[frontend 8080]
  subgraph Compose
    Front --> Back[backend 8000]
    Init[init] --> PG[(postgres)]
    Init --> Static[static]
    Static --> Front
    Back --> PG
    Back --> R[(redis)]
    Beat[beat] --> R
    R --> Worker[worker]
    Worker --> PG
    Backup[backup] --> PG
    Backup --> Media[Media mount]
    Back --> Media
    Observer[observer] --> PG
    Prom[prometheus] --> Observer
    Prom --> Alert[alertmanager]
    Graf[grafana] --> Prom
  end
```

[Base Compose](../../compose.yaml) uses service DNS on the project network. Named volumes pg, cache and static persist their respective data. Media and private backup storage are host mounts. The init container runs migrations and collects static assets.

| Local inspection on 2026-12-19 | Services |
|---|---|
| Running and healthy | postgres, redis, backend, frontend, backup |
| Running, no health result shown | observer, prometheus, alertmanager |
| Completed normally | init (0) |
| Exited | worker (137), beat (137), grafana (128) |

Exit codes alone do not identify a cause. No services were restarted. [Monitoring](../../compose.monitor.yaml) declares Prometheus v3.5.0 on loopback 9090, Alertmanager v0.28.1 on 9093 and Grafana 12.3.2 on 3000.

[Development](../../compose.dev.yaml) mounts backend code and uses runserver. [Production](../../compose.prod.yaml) replaces the web binding with 443 to 8443 and configures HTTPS origins. [Release](../../compose.release.yaml) supplies revision tags. [Tests](../../compose.test.yaml) use a separate database. A local deployment does not demonstrate production reachability.
