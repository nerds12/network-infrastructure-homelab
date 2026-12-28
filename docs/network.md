[Home](../README.md) / Network design

# Switching, routing and firewall policy

I segmented four physical endpoints with a TP-Link eight-port managed switch and tested isolation and connectivity. I also worked with pfSense routing and firewall policies and used Wireshark to inspect traffic. The question I use to connect these skills is simple. **Where should this particular conversation be allowed to go?**

## What a switch setting changes

On an endpoint port I check both the VLAN that receives untagged frames **on arrival** and how frames leave **toward the PC**. The port VLAN ID (PVID) classifies untagged ingress. Untagged membership controls whether the switch removes that VLAN’s tag on egress. Editing only one side can leave a machine sending and receiving in different VLANs.

On a tagged uplink I compare the permitted VLANs at both ends. If a hypervisor bridge and a VM are in the path, I also check which layer handles the tag. A guest receiving an untagged virtual interface should not be configured to expect that same outer tag.

### Reference design for a repeatable test

The following plan uses invented VLAN IDs and documentation prefixes. It illustrates four endpoint roles. It does **not** reproduce the switch configuration or imply that the example services were installed on the physical PCs.

| Endpoint role | Example access VLAN and PVID | Subnet | Gateway | Test purpose |
| --- | --- | --- | --- | --- |
| A · administration | 10 | `192.0.2.0/26` | `192.0.2.1` | Management access |
| B · services | 20 | `192.0.2.64/26` | `192.0.2.65` | DNS test destination |
| C · client | 30 | `192.0.2.128/26` | `192.0.2.129` | Normal user traffic |
| D · isolated | 40 | `192.0.2.192/26` | `192.0.2.193` | Negative control |

A /26 creates blocks of 64 addresses with 62 ordinary host addresses per block. The service `192.0.2.70` and client `192.0.2.140` are on different networks. For this example, an 802.1Q uplink carries the four tagged VLANs to a routing boundary. Each endpoint port is an untagged member of its assigned VLAN, with matching PVID. Check for unintended default VLAN membership before treating those ports as isolated.

### How I would roll out that plan

1. Save the current switch and firewall configuration privately. Identify an independent management path and keep it usable.
2. Create the VLANs. Prepare the tagged uplink, corresponding virtual networking and gateway interfaces before moving clients.
3. Assign a test port, set its PVID, check membership and connect one endpoint. Verify the prefix, gateway and DNS information.
4. Confirm local gateway reachability and traffic to one permitted service. Check a deliberately denied destination from the same source.
5. Move one additional endpoint at a time. Save the working switch configuration and repeat the tests after any policy change.

## Following a routed connection

Consider a DNS lookup from C to the service on B’s network. This example assumes plain IPv4 DNS without inter-VLAN NAT.

1. **Endpoint.** The client applies its /26 mask. The server is remote, so the client resolves the gateway’s MAC address using ARP. The IP destination remains `192.0.2.70`.
2. **Switch.** The access port classifies the untagged frame into VLAN 30. The uplink carries the frame with the appropriate VLAN tag.
3. **Firewall.** For ordinary pfSense interface rules I start on the client-facing interface where the new packet enters. I check existing state and applicable floating or group rules before interpreting the first matching interface rule.
4. **Routing.** If permitted, the firewall routes toward VLAN 20, decrements the IPv4 TTL and builds a new Ethernet frame for that segment. The routed packet still has the original source and destination IPs.
5. **Service.** The resolver needs a listener on the right address and protocol, permission to serve this client and a usable return path.
6. **Return.** A matching response normally uses the firewall’s state. A successful reply doesn’t grant the server permission to initiate an unrelated connection back to C.

A same-subnet conversation is different. If both hosts share a VLAN and resolve each other locally, they can exchange frames without visiting the routed firewall. In that case I would inspect switch membership and endpoint controls first.

## What a policy test needs to prove

This is an illustrative acceptance matrix. The last column describes evidence to collect on a retest. The rows are not historical pass records.

| Source | Destination | Intended decision | Evidence to collect |
| --- | --- | --- | --- |
| C | DNS service, UDP 53 | Allow | Matched query and reply plus resolver log |
| C | DNS service, TCP 53 | Allow | A successful DNS query forced over TCP |
| C | Management UI, TCP 8006 | Deny | Matching firewall block and a successful control from A |
| A | Management UI, TCP 8006 | Allow | HTTPS session to the intended management host |
| D | DNS service, UDP 53 | Deny in this exercise | Block at the policy boundary while C’s control query succeeds |
| B | New connection to C | Deny unless explicitly required | Fresh flow and matching policy evidence, separate from a DNS response |

A timeout alone is weak evidence of isolation. The service could be stopped, its host firewall could be dropping requests or the return route could be missing. I pair a negative test with a known-good positive control and a log or capture at the enforcement point.

After changing a rule I use a fresh connection. An existing state may continue passing traffic. I also test IPv6 separately where enabled. The IPv4 table above makes no claim about IPv6 enforcement.

[DNS tests →](dns.md) · [Packet analysis →](packets.md)
