[Home](../README.md) / Operations

# Changing and recovering the lab

These are the procedures I would use to repeat a change or recover service. They apply lessons from the [actual troubleshooting cases](cases.md). They are not a claim of a timed disaster-recovery drill.

## Before a network change

My riskiest dependency is the path I am using to administer the equipment. A change to the bridge, switch port or gateway can remove my ability to undo it remotely.

| Decision | Example for moving a test PC into another VLAN |
| --- | --- |
| Scope | One endpoint port. Leave the management port and other clients unchanged |
| Known-good state | Record old VLAN membership, PVID, lease, gateway, resolver and a working service test |
| Dependencies | Destination VLAN, tagged uplink, gateway interface, DHCP scope and firewall policy |
| Backout route | Working local console and a private copy of the previous configuration |
| Success criteria | Correct new lease, a permitted DNS answer, the expected block and continued management access |
| Stop condition | Loss of management, unexpected access, missing lease or disruption to an unrelated endpoint |

### Execution and rollback

1. Confirm the destination path before moving the endpoint. Test from an existing member if possible.
2. Change one access port’s membership and PVID. Check the link, renew the test client’s lease when appropriate and read the resulting settings.
3. Run a positive and a negative application test. Confirm the negative result at the policy boundary using the [test matrix](network.md#what-a-policy-test-needs-to-prove).
4. If a stop condition occurs, restore the previous port membership and PVID. Reacquire the original lease, verify the previous positive control and confirm management is reachable. Record the step that failed.
5. If the test passes, save the intended configuration, check another endpoint for side effects and record the new baseline.

## Triage by symptom

| Report | First distinction | Evidence that decides the next step |
| --- | --- | --- |
| “I can’t reach anything.” | One endpoint or several? | Compare link state, address, prefix and gateway against a working peer |
| “Only names fail.” | Default resolver or DNS service? | Compare explicit and default lookups, then match a query at the resolver |
| “The VM is unreachable.” | Guest-specific or shared bridge? | Compare another guest, bridge state, VM console and route |
| “Grafana is empty.” | No samples or no matching panel data? | Check target health, last sample time, labels and dashboard range |
| “Isolation stopped working.” | New connection or existing state? | Trace a fresh flow, check its actual path and match the rule or state |
| “A container is running but unavailable.” | Process, listener or path? | Compare the container status, published protocol and client response |

## Recovery after a host outage

I would work in dependency order and keep an independent console available. The path changes if the affected service supplies the DNS or routing I normally use to reach it.

- [ ] **Physical layer.** Verify power, storage visibility, host link and switch state. Check for a larger failure before restarting individual services.
- [ ] **Host.** Use the console to verify storage availability, management address, bridge membership and the expected gateway. Confirm a new management session works.
- [ ] **Routing.** Where the test path depends on pfSense, verify VM state, interface assignments, routes and policy. Confirm both an allowed flow and an intended denial.
- [ ] **Guest.** Check Ubuntu’s address, gateway, resolver and attached storage. Confirm the VM obtained the intended address before assuming an old bookmark is valid.
- [ ] **Containers.** Check restart behavior, listener ownership, required mounts and service logs. Verify the resolver from a client before trusting a dashboard.
- [ ] **Monitoring.** Check exporter reachability from Prometheus, a fresh successful scrape and updated Grafana series. Inspect the gap so stale data is not mistaken for recovery.
- [ ] **Closeout.** Repeat the original failed operation from the affected client. Record the remaining risk, time window and follow-up action privately.

## What I would protect

| Asset | Private recovery material | Restore acceptance test |
| --- | --- | --- |
| Proxmox and guests | Host network settings, storage mapping and independent guest backups | Restore a guest under a distinct identity on an isolated network and verify its services |
| Switch and firewall | Configuration exports, dependency notes and console access | Validate management access and the positive and negative policy tests |
| Pi-hole and Docker | Persistent service data, deployment definitions and separate secrets | Confirm a known allowed lookup and a controlled local policy decision |
| Monitoring | Scrape configuration, dashboard definitions and data-source mapping | Verify new timestamps, the correct instance and each expected series |

A snapshot can speed up backout, but it can disappear with the host or its storage. My next recovery milestone is an isolated restore from an independent copy. I would keep the restored guest disconnected from the original network until its addressing, DHCP behavior and identity were safe.

## Sample NOC handoff

> **Impact** — Ubuntu resource panels lost current samples. No user-facing application outage was established.
>
> **Finding** — Prometheus could not resolve the exporter’s container name. Collection failed before the HTTP request.
>
> **Action and verification** — Changed the target to the VM endpoint on TCP 9100. Prometheus reported UP and Grafana displayed metrics again.
>
> **Remaining risk** — The scrape depends on a stable VM address. Validate service discovery in a test network before changing the working target.

[What I learned →](decisions.md)
