[Home](../README.md) / Troubleshooting

# Three failures I worked through

These are reconstructions of my lab work. I’ve shortened error text and removed addresses. Follow-up tests are identified separately so the difference between a result and a proposed check stays clear.

## 01 · The host had link, but the Proxmox UI was unreachable

**Impact.** I had installed the hypervisor but couldn’t manage it from the network.

**What narrowed it down.** The address assigned to the management bridge and the address of the machine I was using belonged to different subnets. I hadn’t built a routed path between those networks. The setup failed before browser authentication or VM configuration mattered.

**Change and result.** From the console I corrected the `vmbr0` management address and gateway for the connected LAN and reloaded the network configuration. The UI became reachable.

**Why this fixed it.** A host uses its prefix to decide whether a destination is local. If the client considers the management address remote, it sends frames toward a gateway. With no route to the other subnet, a working cable cannot complete the path.

**What I’d do on the next change.** Record the old address, prefix, gateway, bridge ports and switch configuration. Keep the console open. Check the client route and neighbor table, then open a fresh HTTPS session. A previous browser tab can hide a broken reconnect.

[Build context](build.md) · [Recovery sequence](operations.md)

## 02 · One DNS deployment exposed three different problems

**Impact.** I needed a stable resolver for lab clients. The container initially couldn’t publish DNS. After that, Ubuntu and Windows presented different symptoms.

| Observation | What it narrowed down | Outcome |
| --- | --- | --- |
| Docker could not bind port 53 and the Ubuntu resolver already held a conflicting socket | Host listener ownership | I resolved the bind conflict so Pi-hole could serve DNS |
| An explicit upstream query worked while normal Ubuntu lookup failed | The host resolver configuration | I found an invalid directive in `/etc/resolv.conf`, corrected it to `nameserver` and verified Ubuntu lookup succeeded |
| A Windows client could ping the VM, yet its DNS query timed out | ICMP had a path. The DNS transaction still needed to be traced | I investigated the client’s resolver selection and Pi-hole’s listening policy. I don’t have a confirmed single cause for that timeout |

**The useful comparison.** An explicit query to a known resolver bypassed the bad default resolver configuration. That gave me a control test. It also explained why treating every symptom as a Docker problem would have wasted time.

**What I’d verify next on Windows.** Run one query through the default resolver and one directly against Pi-hole. Match the question and time with the Pi-hole log. If the request never arrives, inspect client DNS selection, transport and the intervening policy. If it arrives, check how Pi-hole classified it and whether a response made it back.

[DNS diagnostic procedure](dns.md) · [Inspect a six-frame example](packets.md)

## 03 · A failed scrape looked like a dashboard problem

**Impact.** Grafana could not show the expected host metrics because Prometheus was failing to collect them.

**Evidence.** The Prometheus target was down. Its error contained `lookup node-exporter … no such host`. The lookup was going to an external DNS resolver. The expected destination was a container service name on port 9100.

**Reasoning.** There was no resolved destination for the TCP connection. I could rule out dashboard panel formatting as the cause of this scrape failure. I also couldn’t infer that Node Exporter was down. The failed lookup happened earlier in the request.

**Change.** I substituted the reachable Ubuntu VM address and kept the exporter port.

| Scrape target | Result |
| --- | --- |
| `node-exporter:9100` | Name lookup failed in the Prometheus environment |
| `<ubuntu-vm-address>:9100` | Target reported **UP** and the Grafana dashboard displayed metrics |

**Tradeoff.** This restored collection through the reachable VM endpoint. It left a dependency on a stable address and an accessible port. A future change would place the services on a shared user-defined network with working service discovery, then test from the scraper’s network context before removing the previous path.

**How I would prevent a false recovery.** Check the target’s last scrape, inspect `up` over several intervals, confirm fresh host series and compare the dashboard’s instance selection with the new target. Changing the target can also change the `instance` label and break a saved filter.

[Prometheus queries and dashboard](monitoring.md) · [View the offline walkthrough](../index.html)
