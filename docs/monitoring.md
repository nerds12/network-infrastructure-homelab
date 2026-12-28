[Home](../README.md) / Monitoring

# When Grafana goes blank, start with the scrape

I used Node Exporter, Prometheus and Grafana to follow resource use on the Ubuntu VM. I used the community [Node Exporter Full dashboard, ID 1860](https://grafana.com/grafana/dashboards/1860-node-exporter-full/). The [four-panel dashboard in this repository](../examples/ubuntu-overview.json) is a separate, compact example built for this walkthrough.

![Grafana queries Prometheus, which scrapes Node Exporter. Responses return host metrics and query results.](../assets/metrics.svg)

## Working backward from a panel

| Question | Where I look | What the answer means |
| --- | --- | --- |
| Is the graph showing the right time and instance? | Grafana time range, data source and variables | A saved filter may point at an old target |
| Does Prometheus have that series? | Expression browser with the panel query | A series here moves the investigation toward the dashboard |
| Is Prometheus collecting new samples? | Targets, last scrape, error and `up` | A failed scrape explains a gap upstream of Grafana |
| Can the scraper reach the exporter? | Name resolution and HTTP from the scraper’s network context | A host-side request alone cannot prove container reachability |
| Is this the intended machine? | Exporter configuration, host filesystem view and metric labels | An exporter in a container can expose an unexpected view of the system |

The machine I was monitoring was the Ubuntu guest. A graph of guest CPU activity cannot establish that the whole Proxmox host is idle. For a containerized exporter I would also validate the host mounts, namespace choices and root filesystem mapping before using a filesystem panel for capacity decisions.

## Two ways to address the exporter

My original `node-exporter:9100` target failed because the name did not resolve from Prometheus. The error pointed to an external DNS server. I used the Ubuntu VM address with port 9100 and verified that the target came up and Grafana showed data.

| Approach | Benefit | Dependency |
| --- | --- | --- |
| Reachable VM address and published port, used in the fix | Does not require Docker service-name resolution | Stable address, restricted exposure and a routable path back to the VM |
| Shared user-defined Docker network, proposed improvement | Service names can survive container address changes | Both participants must share compatible networking and the exporter must expose the intended host view |

If I redesign this, I will verify the exporter’s network mode before using a Compose name. A host-networked exporter does not automatically gain a service alias on another container’s bridge. The target must match the actual deployment.

## Four questions behind my example dashboard

The example scrape job is named `ubuntu`. The panels below correspond directly to the included JSON. The expressions assume the standard Node Exporter metrics are present.

### 1. Did the last scrape work?

```promql
up{job="ubuntu"}
```

A value of 1 means the last scrape succeeded. Zero indicates a failed scrape. An absent series may mean the job is missing or a filter no longer matches. A successful scrape cannot tell me that Pi-hole can answer a Windows client.

### 2. How much CPU time was non-idle?

```promql
100 * (1 - avg by (instance) (rate(node_cpu_seconds_total{job="ubuntu",mode="idle"}[5m])))
```

The counter accumulates idle seconds per CPU. I calculate a rate per series before averaging across cores. Subtracting from 1 gives the non-idle fraction. This includes time in modes such as I/O wait, so I investigate those modes before concluding a workload needs more CPU.

### 3. How much memory is unavailable?

```promql
100 * (1 - node_memory_MemAvailable_bytes{job="ubuntu"} / node_memory_MemTotal_bytes{job="ubuntu"})
```

Linux can reuse memory occupied by caches. Available memory gives a more useful starting point than free memory alone. I compare a sustained rise with process behavior, swapping and the workload at the time.

### 4. How much root filesystem space can an ordinary process use?

```promql
100 * node_filesystem_avail_bytes{job="ubuntu",mountpoint="/"} / node_filesystem_size_bytes{job="ubuntu",mountpoint="/"}
```

This panel shows **available** percentage, so a falling line matters. I check the device label and mountpoint first. The guest’s available root space and the underlying Proxmox storage pool are separate capacity questions.

## How I read a baseline

I used normal activity in Grafana as a reference for resource trends. To repeat that comparison, I would use equivalent idle and active windows, keep the same instance and time range, and record what changed. A brief CPU spike during a restart deserves a different response from sustained memory pressure during normal activity.

For example, if all resource panels go blank at once, I first compare `up` with the gap. If the target stayed up and only one panel vanished, I check its labels and the collector that emits the metric. Those two patterns call for different first actions. The examples here are diagnostic scenarios, not measured performance claims.

[Try the configuration](../examples/README.md) · [Review the failed scrape](cases.md) · [Operations runbook](operations.md)
