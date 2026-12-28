[Home](../README.md) / Skills and design review

# What I learned from operating the lab

My CCNA studies gave me a way to predict where a frame or packet should go. The lab gave me a way to check that prediction. The difference became clear when I could ping an Ubuntu VM but still couldn’t get the DNS response I expected from Windows.

## Skills I can demonstrate

| Skill | Work behind it | How I would demonstrate it |
| --- | --- | --- |
| Physical networking | Segmented four physical computers on a managed TP-Link switch | Trace an untagged frame, explain PVID versus membership and predict the gateway MAC on a routed flow |
| IPv4, DHCP and routing | Configured management networking and worked with reservations | Calculate the [example /26 boundaries](network.md), inspect a lease and explain the selected next hop |
| Firewall troubleshooting | Configured pfSense policies and checked isolation | Use an allowed control and a logged denial to distinguish policy from a stopped service |
| Virtualization | Installed Proxmox, provisioned guests and recovered bridge access | Identify the host, bridge, virtual NIC and guest settings that could each break access |
| Linux administration | Worked through SSH, inspected services and fixed a resolver directive | Explain why an explicit query succeeded while the host’s normal lookup failed |
| Containers | Ran Pi-hole and monitoring services with Docker and Portainer | Identify a listener conflict and compare host reachability with container DNS |
| Packet analysis | Inspected network traffic with Wireshark | Pair requests and responses and explain the limits of a [client-side capture](packets.md) |
| Monitoring | Used Node Exporter, Prometheus and Grafana to understand resource trends | Trace a failed scrape and interpret the [four PromQL examples](monitoring.md) |
| Incident communication | Reconstructed each failure with a testable next step | Give a concise [handoff](operations.md#sample-noc-handoff) that separates impact, evidence, action and remaining risk |

## The decisions I would defend

### One host with separate guests

Running the firewall lab and Ubuntu on one OptiPlex made it practical to learn both networking and system administration. Separating the guests let me work on Ubuntu without changing the firewall’s operating system. They still depend on the same power, host, networking and storage. I would call this a single-host lab with shared failure points.

### Centralized DNS

Pi-hole gave me a common place to inspect queries and filter names. That improved my ability to compare what a client requested with what the resolver received. It also made resolver availability important to more clients. A second unfiltered resolver would weaken consistent policy. A second independent resolver with equivalent policy is the design I would evaluate.

### Service names and fixed addresses

The quickest effective fix for the scrape was to use the reachable VM endpoint. I can explain its cost. The dashboard now depends on a path to that address and may carry the address in its instance labels. A service name is more portable only when the consuming process can actually resolve it. I would test that from Prometheus before changing anything.

### What matters during an incident

In a support role I would first establish who is affected and which operation is failing. “DNS is down” is too broad if one Windows client is timing out while Ubuntu is answering explicit lookups. I would give the next technician the test source, destination, protocol, time and observed result. That lets them reproduce the failure without repeating the entire investigation.

## Design review and next experiments

These are future projects. Each has a concrete condition for calling it complete.

| Priority | Question | Completion test |
| --- | --- | --- |
| 1 | Can I recover if the OptiPlex storage fails? | Restore an Ubuntu backup into an isolated network, validate data and service checks, then record elapsed recovery time |
| 2 | How do I see an outage when the monitoring VM is down? | Use a separate device to check an approved DNS question while the test resolver is deliberately offline and confirm the failure and recovery are recorded |
| 3 | Can I remove the exporter’s address dependency? | Validate the network mode, resolve the exporter internally, recreate the test service and verify collection continues through the same name |
| 4 | Can I detect a broken client path even when `up` is 1? | Compare a successful exporter scrape with a failing synthetic DNS test and route an alert to a private test destination |

I keep planned Active Directory expansion, a dedicated security sandbox and public uptime reporting out of the completed lab inventory. They would need their own build records and acceptance tests.

[Back to the project overview](../README.md) · [Reproduce the examples](../examples/README.md)
