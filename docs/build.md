[Home](../README.md) / Build journal

# From a desktop to a virtualization host

I wanted a machine I could leave in place while I changed the systems running on it. The OptiPlex gave me a physical host for both an Ubuntu server and a virtual firewall. A separate managed switch let me change real endpoint connectivity without rebuilding the guests.

This is the build in dependency order. I distinguish the work I completed from the checks I would use to repeat it.

## 1. Make storage visible before diagnosing the installer

The Proxmox installer initially couldn’t see the SSD. The Dell storage controller was in RAID / Intel RST mode. Switching the controller to AHCI on this build made the disk visible, which let me proceed with installation.

That experience changed my first question when an installer shows an empty disk list. Does the firmware see a drive, and how is it presenting that drive to the operating system? Recreating installation media would have left the controller mode unchanged.

**On an existing machine** I would first preserve the storage configuration, confirm backups and check for RAID or an installed OS that depends on its current controller driver. Changing modes can make an existing installation unbootable. This was a fresh lab build.

## 2. Put management on the correct network

I installed Proxmox VE and used its Linux bridge, `vmbr0`, for management connectivity. The first address I chose was on a different subnet from the network I was using. After I corrected the bridge address and gateway from the local console, I could reach the web interface.

The distinction that mattered was between the physical link, the bridge and the host’s own IP configuration. A cable can have link while the host is unreachable at Layer 3. A guest can attach to the bridge and still have its own completely different address.

| Component | Its job | What I check before changing it |
| --- | --- | --- |
| Physical Ethernet adapter | Moves frames between host and switch | Carrier, interface identity and switch membership |
| Linux bridge | Forwards frames between attached interfaces | Bridge ports, VLAN handling and where the host IP lives |
| Management interface | Gives the administrator a path to the host | Address, prefix, route and a reachable next hop |
| Guest virtual NIC | Presents Ethernet to one VM | Correct bridge, tag handling, guest link and lease |

Read-only checks at a Linux console, with interface names adjusted to the host.

```sh
ip -br link
ip -br address
ip route
bridge link
bridge vlan show
```

I compare the address **and prefix** with the intended subnet. A default route helps with remote destinations. For a directly connected management client, the host must first be able to reach it on-link. I keep console access available until a second management session works.

## 3. Separate the guests by function

| Guest | Work I did | Why I separated it |
| --- | --- | --- |
| Ubuntu Server | Installed the guest, obtained a lease on `ens18`, used SSH and ran Docker services | I can troubleshoot Linux listeners, DNS and containers inside one guest |
| pfSense | Built a virtual firewall and practiced routing, segmentation and policy checks | A separate guest makes it easier to reason about routed traffic and firewall state |

I allocated virtual CPU, memory and storage to the guests. I treat those as shared resources. Adding vCPUs does little for a workload waiting on disk, and giving all available memory to guests leaves little room for the host. I use observed demand to guide changes. I don’t publish guessed CPU counts, RAM sizes or storage capacity.

The firewall is part of the lab. My virtual routing exercises and the physical VLAN tests are distinct pieces of work. The [network design](network.md) illustrates how to connect them without implying every household packet traverses pfSense.

## 4. Build the Linux service layer

I used Docker on Ubuntu and Portainer to manage containers. Pi-hole provides DNS filtering. Prometheus collects host metrics from Node Exporter, and Grafana queries Prometheus. This is why I check three different things when a container appears healthy in the UI.

1. **Process** — is the expected container running, or does it repeatedly restart?
2. **Socket** — which address, protocol and port does it actually use?
3. **Client** — can the intended consumer reach that socket and receive a valid application response?

```sh
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'
docker network ls
docker inspect --format '{{json .NetworkSettings.Networks}}' node-exporter
docker inspect --format '{{.HostConfig.RestartPolicy.Name}}' node-exporter
```

These commands inspect a local Docker installation. I substitute the actual container name and keep the output private. Membership and restart policy answer different questions. An automatically restarted container can still be attached to the wrong network.

## 5. Make the services findable

The server started with DHCP. I practiced DHCP reservations to keep service addresses predictable, then checked the lease and DNS settings clients received. The reservation and the resolver a client learns are independent. A stable server address helps very little if the client is still querying the router.

I configured Ubuntu VM startup and Docker restart behavior for core services. Boot order alone cannot guarantee readiness. The useful follow-up is to check a client lookup, a fresh Prometheus sample and a current panel after startup. The [recovery checklist](operations.md) describes how I would test a full restart.

## 6. Add real endpoint boundaries

Four physical computers and the TP-Link switch gave me a way to test separation beyond the hypervisor. I could change a port’s VLAN treatment, compare reachability and inspect traffic from a real endpoint. The important skill was predicting what a packet should do before capturing it.

[Switching and firewall policy →](network.md) · [Read the three incident notes →](cases.md)
