[Home](../README.md) / DNS and DHCP

# From a Windows lease to a Pi-hole answer

I deployed Pi-hole on Ubuntu using Docker, managed the service with Portainer and reviewed DNS activity. The most useful lesson was learning to separate three roles on the same VM. Ubuntu is a DNS **client**, Docker publishes a network **socket**, and Pi-hole is the **server** answering other clients.

## The service path

| Stage | What happens | What I inspect |
| --- | --- | --- |
| Lease | DHCP provides an address, prefix, gateway and DNS options | Active adapter, lease time and actual DNS server list |
| Client | A program makes a lookup or uses cached data | Default versus explicit resolver, VPN policy and browser DNS settings |
| Transport | Traditional DNS normally starts over UDP 53 and must also support TCP 53 | Firewall path, the VM address and both published protocols |
| Filtering | Pi-hole evaluates the requested name against local settings and filtering policy | Query name, type, client, time and disposition |
| Resolution | An eligible query can be answered locally, from cache or through an upstream resolver | Upstream status and the reply’s DNS response code |
| Return | A matching reply must reach the requesting client | Reversed endpoints and ports, matching transaction ID and question |

A DHCP reservation gives a server a predictable address when it obtains a lease. A DHCP DNS option tells clients which resolver to use. Changing the router’s upstream DNS setting can leave clients querying the router, which may hide individual client identities from Pi-hole.

## What went wrong on the server

The initial port conflict involved the Ubuntu resolver and Docker’s attempt to bind port 53. A process listening on a loopback address can conflict with a request to bind all addresses on that port. Before changing anything, I identify the socket owner and scope.

```sh
sudo ss -lntup 'sport = :53'
docker ps --format 'table {{.Names}}\t{{.Ports}}'
readlink -f /etc/resolv.conf
cat /etc/resolv.conf
getent ahostsv4 example.com
```

For a rebuild I would prefer publishing only on the intended interface address if compatible with the host resolver, and check both TCP and UDP. I would preserve working host DNS while making that change. I would also check filtering at the router and Docker host. A working resolver should be available only to intended clients.

A second issue was a malformed resolver directive. An explicit upstream query succeeded even though the normal Ubuntu lookup failed. Correcting the `nameserver` entry restored the host lookup. On a managed Ubuntu installation I first check whether Netplan, DHCP or `systemd-resolved` owns the configuration. A manual edit to a generated file can disappear on renewal or reboot.

## My Windows comparison test

The original symptom was a successful ping and a timed-out DNS lookup. These read-only checks show how I would narrow it down on a retest. Use the trusted lab resolver’s actual address when prompted.

```powershell
$Resolver = Read-Host 'Lab DNS server address'
Get-DnsClientServerAddress
ipconfig /all
nslookup example.com
nslookup example.com $Resolver
Resolve-DnsName example.com -Server $Resolver -Type A -DnsOnly -TcpOnly
```

The final command tests a DNS exchange over TCP. A TCP port check alone would only show that something accepted a connection.

| Result | Strongest next check |
| --- | --- |
| Direct query works, default lookup fails | Compare the selected resolver, active adapters, VPN name policy and lease |
| Neither works and no query appears in Pi-hole | Check the actual destination in a client capture, port mapping, firewall and resolver logging settings |
| The query appears and the client still times out | Check for an outgoing reply, client policy, upstream failure and return routing |
| The client receives `NXDOMAIN` | It received a DNS response. Check the requested name, local records and filter decision |
| Browser succeeds without a matching new query | Consider cache, encrypted DNS, another address family or another resolver |

For a controlled filtering test I would compare a known allowed name with a temporary local test entry, confirm the decision in the query log and remove the test entry. I would avoid using a live browsing history as evidence. A blocked response may be a null address, a negative answer or another configured behavior. The response alone does not identify the policy that produced it.

## What this deployment can and cannot tell me

Pi-hole can show the DNS traffic that reaches it. It cannot establish that every application used it. An alternate resolver, encrypted DNS, cached content or an application using a literal IP can change the path. A DNS answer also says nothing about the subsequent TLS session or HTTP response.

The Ubuntu guest hosts the resolver and several monitoring services. A guest outage can therefore break name resolution and remove the dashboard I would normally use to investigate it. That dependency is why my [recovery sequence](operations.md) starts with local access and basic connectivity.

[Incident notes](cases.md) · [Wireshark walkthrough](packets.md)
