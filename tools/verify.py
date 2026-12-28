"""Offline checks for this portfolio. Python 3.10+, no external packages."""

import json
import re
import sys
import unittest
from ipaddress import IPv4Address, IPv4Network
from pathlib import Path
from struct import unpack_from
from xml.etree import ElementTree

sys.dont_write_bytecode = True
from make_capture import FIXTURE, capture

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def wordsum(data):
    """Verify a complete header including its checksum."""
    if len(data) % 2:
        data += b"\0"
    return sum((a << 8) + b for a, b in zip(data[::2], data[1::2])) % 65535


class Portfolio(unittest.TestCase):
    def test_packet_fixture(self):
        raw = FIXTURE.read_bytes()
        self.assertEqual(raw, capture())
        self.assertEqual(unpack_from("<IHHIIII", raw), (0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
        offset, times, records = 24, [], []
        while offset < len(raw):
            sec, usec, size, wire = unpack_from("<4I", raw, offset)
            times.append(sec * 1_000_000 + usec)
            offset += 16
            packet = raw[offset:offset + size]
            offset += size
            self.assertEqual(size, wire)
            self.assertEqual(len(packet), size)
            self.assertEqual(packet[12:15], b"\x08\x00\x45")
            ip, udp, dns = packet[14:34], packet[34:], packet[42:]
            self.assertEqual(unpack_from("!H", ip, 2)[0], size - 14)
            self.assertEqual(ip[9], 17)
            self.assertEqual(wordsum(ip), 0)
            src, dst, n, check = unpack_from("!4H", udp)
            self.assertEqual(n, len(udp))
            self.assertNotEqual(check, 0)
            self.assertEqual(wordsum(ip[12:20] + b"\x00\x11" + udp[4:6] + udp), 0)
            qid, flags, questions, answers, authority, extra = unpack_from("!6H", dns)
            self.assertEqual((questions, extra), (1, 0))
            reverse = bool(flags & 0x8000)
            endpoints = ["192.0.2.140", "192.0.2.70"]
            ports = [53000 + qid - 0x1000, 53]
            if reverse:
                endpoints.reverse()
                ports.reverse()
            self.assertEqual([src, dst], ports)
            self.assertEqual([str(IPv4Address(ip[p:p+4])) for p in [12, 16]], endpoints)
            records.append((qid, reverse, flags & 15, answers, authority))
            host = {0x1001: b"portal", 0x1002: b"missing", 0x1003: b"quiet"}[qid]
            self.assertEqual(dns[13:13+len(host)], host)
            if answers:
                self.assertEqual(str(IPv4Address(dns[-4:])), "198.51.100.42")
        self.assertEqual([t-times[0] for t in times], [0, 12000, 100000, 108000, 200000, 1200000])
        self.assertEqual(records, [
            (0x1001, False, 0, 0, 0), (0x1001, True, 0, 1, 0),
            (0x1002, False, 0, 0, 0), (0x1002, True, 3, 0, 1),
            (0x1003, False, 0, 0, 0), (0x1003, False, 0, 0, 0),
        ])

    def test_dashboard_matches_guide(self):
        model = json.loads(read("examples/ubuntu-overview.json"))
        job = read("examples/prometheus.yml")
        self.assertIn("job_name: ubuntu", job)
        self.assertIn("'192.0.2.70:9100'", job)
        queries = re.findall(r"```promql\n(.+?)\n```", read("docs/monitoring.md"))
        panels = model["panels"]
        self.assertEqual(len(queries), 4)
        self.assertEqual([p["targets"][0]["expr"] for p in panels], queries)
        self.assertEqual(len({p["id"] for p in panels}), 4)
        ds = model["__inputs"][0]["name"]
        for panel in panels:
            target = panel["targets"][0]
            self.assertIn('job="ubuntu"', target["expr"])
            self.assertEqual(target["datasource"], panel["datasource"])
            self.assertEqual(panel["datasource"]["uid"], "$" + "{" + ds + "}")

    def test_subnet_plan(self):
        guide = read("docs/network.md")
        subnets = list(IPv4Network("192.0.2.0/24").subnets(new_prefix=26))
        for subnet in subnets:
            self.assertIn(f"`{subnet}` | `{subnet[1]}`", guide)
        self.assertIn(IPv4Address("192.0.2.140"), subnets[2])
        self.assertIn(IPv4Address("192.0.2.70"), subnets[1])

    def test_local_links(self):
        paths = {p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*")
                 if p.is_file() and ".git" not in p.parts}
        for doc in sorted(p for p in paths if p.endswith(".md")):
            for url in re.findall(r"\]\(([^)]+)\)", read(doc)):
                if url.startswith("https://"):
                    continue
                name, _, fragment = url.partition("#")
                target = (ROOT / doc).parent / name if name else ROOT / doc
                path = target.resolve().relative_to(ROOT).as_posix()
                self.assertIn(path, paths, f"{doc} points to missing {url}")
                if fragment:
                    headings = re.findall(r"^#+ (.+)$", read(path), re.M)
                    slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                             for h in headings}
                    self.assertIn(fragment, slugs, f"Broken anchor in {doc}")

    def test_diagrams(self):
        for svg in ["assets/topology.svg", "assets/metrics.svg"]:
            tree = ElementTree.fromstring(read(svg))
            self.assertIsNotNone(tree.find("{*}title"))
            self.assertIsNotNone(tree.find("{*}desc"))
            ids = {el.get("id") for el in tree.iter() if el.get("id")}
            for el in tree.iter():
                if "href" in el.attrib:
                    self.assertIn(el.attrib["href"], {"#" + i for i in ids})

    def test_private_data_guardrails(self):
        # Heuristic checks for documentation edits, never a substitute for manual review.
        docs = list((ROOT / "docs").glob("*.md")) + list((ROOT / "examples").glob("*"))
        docs += [ROOT / "README.md", ROOT / "index.html", *list((ROOT / "assets").glob("*.svg"))]
        examples = [IPv4Network(s) for s in (
            "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24", "127.0.0.0/8", "0.0.0.0/32")]
        for doc in docs:
            if doc == FIXTURE or not doc.is_file():
                continue
            text = doc.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"-----BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{30,}")
            for address in re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text):
                self.assertTrue(any(IPv4Address(address) in net for net in examples), doc.name)


if __name__ == "__main__":
    unittest.main(verbosity=2)
