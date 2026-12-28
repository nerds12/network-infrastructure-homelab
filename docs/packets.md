[Home](../README.md) / Packet analysis

# A negative answer and a missing answer look different

I use Wireshark to check what actually crossed an interface. This exercise gives you a small capture you can inspect yourself. I used synthetic packets so the evidence is repeatable without publishing client history.

**[Open the six-frame capture](../examples/dns-lab.pcap)** · [View the Python generator](../tools/make_capture.py) · [Reproduce the bytes](../examples/README.md)

## Choose the observation point first

Imagine a capture at the client’s untagged Ethernet interface. The client is `192.0.2.140/26` and its DNS server is `192.0.2.70`. The [reference network](network.md) places them in different subnets. The outbound Ethernet destination is the **gateway’s MAC**, while the IP destination is the **DNS server**. The capture deliberately omits neighbor discovery and assumes the next-hop MAC is already known.

The absence of 802.1Q tags at this access port is expected. Inspecting an untagged client capture alone cannot establish what a trunk carried.

## Read the frames

Start with the Wireshark display filter `dns`. Expand the DNS fields and compare the transaction ID, flags, question name and answer count. The times below are relative to frame 1.

| Frame | Time | Transaction | What appears on the wire |
| --- | --- | --- | --- |
| 1 | 0 ms | `0x1001` | Client port 53001 asks for the A record of `portal.lab.test` |
| 2 | 12 ms | `0x1001` | Reply from UDP 53 with one A record, `198.51.100.42`, TTL 60 seconds |
| 3 | 100 ms | `0x1002` | Client port 53002 asks for `missing.lab.test` |
| 4 | 108 ms | `0x1002` | NXDOMAIN, zero answers, one authority record |
| 5 | 200 ms | `0x1003` | Client port 53003 asks for `quiet.lab.test` |
| 6 | 1,200 ms | `0x1003` | Same question and transaction ID one second later, no reply in this trace |

These are constructed timings. The two response times of 12 ms and 8 ms are examples of packet pairing, not measurements of the homelab.

### Which result deserves a network investigation first?

Frames 3 and 4 show a complete exchange. The negative response lets me start with the question name, resolver policy and record data. It does not prove Pi-hole blocked the request.

Frames 5 and 6 show a repeated question. The trace ends after the retry. I cannot conclude the server never replied, that the application reached its timeout, or that a firewall dropped the request. The next useful comparison would be a capture on the resolver side during the same test window.

| Display filter | Expected frames | What I learn |
| --- | --- | --- |
| `dns.flags.response == 1` | 2, 4 | Both positive and negative answers are replies |
| `dns.flags.rcode == 3` | 4 | The server returned a name error |
| `dns.id == 0x1003` | 5, 6 | Two attempts appear with no visible response |
| `dns.a == 198.51.100.42` | 2 | The positive reply contains the expected example address |
| `udp.dstport == 53` | 1, 3, 5, 6 | These are the client-to-resolver datagrams |

For these six frames the ID alone cleanly identifies each exchange. On a real trace I also match the addresses, port pair, question, query type and time window. IDs can be reused.

## Repeat from the command line

With TShark installed, run this from the repository root. The `-r` flag reads the example file and `-n` disables name resolution.

```sh
tshark -n -r examples/dns-lab.pcap -Y dns -T fields -e frame.number -e frame.time_relative -e dns.id -e dns.qry.name -e dns.flags.response -e dns.flags.rcode -e dns.a
```

## Where I would capture next

| Client sees | Resolver sees | Next investigation |
| --- | --- | --- |
| Outbound question | No corresponding question | Check that both capture points are correct, then trace VLAN, routing, firewall and published port |
| Outbound question | Question, no outbound answer | Inspect resolver processing, filtering mode, logs and upstream dependencies |
| No received reply | Question and outbound reply | Trace return route, state, translation and endpoint filtering |
| Matched reply | Matched reply | Move up to cache, requested record type, application behavior or the next protocol |

[DNS troubleshooting](dns.md) · [Firewall test matrix](network.md#what-a-policy-test-needs-to-prove)
