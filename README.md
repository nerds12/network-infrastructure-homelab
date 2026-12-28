# Network infrastructure homelab

**Zachary Brockman** · CCNA · Cybersecurity, Mercyhurst University · [LinkedIn](https://www.linkedin.com/in/zachary-brockman-ab388b2a4/)

I turned a Dell OptiPlex 5050 Micro into a Proxmox host, segmented four physical computers on a managed switch and built DNS filtering and monitoring on an Ubuntu VM. I use this lab to answer a question I care about in network operations. **When a service fails, which part of the path actually broke?**

[Three troubleshooting cases](docs/cases.md) · [Build journal](docs/build.md) · [Packet analysis](docs/packets.md) · [Skills and tradeoffs](docs/decisions.md)

![Logical layout. Four physical endpoints connect to a TP-Link switch. The OptiPlex runs Proxmox with pfSense and Ubuntu guests. Ubuntu hosts DNS, container management and monitoring.](assets/topology.svg)

## The failure that changed how I troubleshoot

Grafana had no useful host data. I followed the dependency back to Prometheus and found a failed scrape. The telling part of the error was **`lookup node-exporter … no such host`**. Prometheus was asking an external resolver for a Docker name. It had failed before it could contact the exporter.

I changed the target to the Ubuntu VM’s reachable address on TCP 9100. The target came **UP** and I could see the metrics in Grafana. That restored collection, but it also tied the scrape to the VM address. [How I’d remove that dependency](docs/monitoring.md#two-ways-to-address-the-exporter).

## What I built and how I checked it

| Work | What I verified | Technical detail |
| --- | --- | --- |
| Proxmox VE on the OptiPlex | Restored management access after a subnet mismatch and brought up the Ubuntu guest | [Storage, bridges and startup](docs/build.md) |
| Four physical endpoints on an eight-port TP-Link switch | Tested which devices could communicate across VLAN boundaries and which stayed isolated | [Tagging, PVIDs and test matrix](docs/network.md) |
| Virtual pfSense firewall | Applied routing and firewall policies, checked rule behavior and inspected packets in Wireshark | [Following a routed connection](docs/network.md#following-a-routed-connection) |
| Pi-hole in Docker, managed with Portainer | Resolved a port 53 collision, restored Ubuntu name resolution and investigated a Windows timeout | [DNS from lease to reply](docs/dns.md) |
| Node Exporter, Prometheus and Grafana | Recovered a failed scrape and used dashboard data to establish normal resource behavior | [PromQL and baseline method](docs/monitoring.md) |

## Try the lab offline

**[Open the interactive walkthrough source](index.html)** or download this repository, extract it and open `index.html` in a browser. Trace a failed lookup, inspect a switch decision or recover the metrics pipeline. The walkthrough uses illustrative cases and runs locally without contacting the lab.

Prefer Wireshark? [Download the six-frame DNS example](examples/dns-lab.pcap) using GitHub’s **Download raw file** button and [work through the frames](docs/packets.md). The capture is generated entirely from documentation addresses. No packet was taken from my home network.

| For a closer look | What’s inside |
| --- | --- |
| [Incident notes](docs/cases.md) | What failed, what changed, what I could verify and what remains uncertain |
| [Operations runbook](docs/operations.md) | Safe changes, recovery order, positive and negative tests, and a sample handoff |
| [Configuration examples](examples/README.md) | A Prometheus scrape job, an original four-panel Grafana dashboard and a repeatable packet exercise |
| [Skills and design review](docs/decisions.md) | How the work transfers to a NOC, where the design is fragile and what I would improve next |
| [Validation and references](docs/verification.md) | Reproducible offline checks and the technical documentation behind the examples |

**Scope.** This is my personal lab. The build and incident notes describe my work. Diagrams show logical roles. The sample addressing, policies, packet timestamps and dashboard files are teaching examples. I keep live addresses, client history, secrets and management interfaces private.
