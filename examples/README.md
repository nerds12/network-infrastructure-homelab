[Home](../README.md) / Examples

# Reproduce the checks

The packet exercise and portfolio checks run offline. The monitoring files are reference configurations for an existing private test stack. They contain no credentials, captured client queries or measurements from my lab.

## Explore DNS in Wireshark

Open [dns-lab.pcap](dns-lab.pcap) locally in Wireshark. GitHub users can use **Download raw file**. Apply `dns` as a display filter. Try to identify an answer, a negative response and a question without a visible answer before reading the [frame-by-frame analysis](../docs/packets.md).

The generator uses Python’s standard library and constructs Ethernet, IPv4, UDP and DNS bytes in memory. It never opens a network connection or capture interface. From the repository root, run these commands with Python 3.10 or newer. On Windows, `py -3` can replace `python3`.

```sh
python3 tools/make_capture.py --check
python3 tools/verify.py
```

To generate a separate copy, choose a new filename. The tool refuses to replace an existing file.

```sh
python3 tools/make_capture.py --output my-comparison.pcap
```

## Inspect the monitoring example

1. Read [prometheus.yml](prometheus.yml). The sample job `ubuntu` uses a documentation address. Replace it in a private test copy with the intended Node Exporter endpoint reachable **from Prometheus**. No hosts are queried by the offline checks.
2. For a dedicated test instance, validate the edited configuration with `promtool check config path/to/prometheus.yml`. If adding to an existing system, merge the job into its existing `scrape_configs` list, retain its other jobs and review the diff. Never overwrite the live file with this example.
3. Load the validated test configuration using the normal procedure for that installation. Look for a recent successful scrape and query `up{job="ubuntu"}` in Prometheus.
4. In a test Grafana instance with its Prometheus data source configured, use the dashboard import option and select [ubuntu-overview.json](ubuntu-overview.json). Choose the test data source. Give the dashboard a new name if needed to avoid a collision.
5. Compare all four panels to the [documented expressions](../docs/monitoring.md). Allow several scrapes for the CPU rate. If the root panel is empty, check which filesystem labels and mounts the exporter can see.
6. To remove the example, remove only the test dashboard and revert only the test job. Revalidate the previous configuration and confirm existing targets remain healthy.

The dashboard uses the classic Grafana dashboard JSON format. The monitoring pair illustrates the queries in this portfolio. It is separate from the community dashboard I used during the original build.

[Verification scope and references](../docs/verification.md)
