import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scapy.layers.inet import TCP
from scapy.utils import rdpcap


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import generate_pcap


class EvidenceTests(unittest.TestCase):
    def test_downloaded_evidence_contains_valid_http_messages(self):
        flag = 'flag{01234567-89ab-cdef-0123-456789abcdef}'
        for sample in (flag, 'flag{données-"quoted"}'):
            with self.subTest(sample=sample), tempfile.TemporaryDirectory() as folder:
                path = Path(folder)
                with patch.object(generate_pcap, "__file__", str(path / "generator.py")), \
                     patch.dict(os.environ, {"FLAG": sample}):
                    generate_pcap.build_pcap()
                packets = rdpcap(str(path / "evidence.pcap"))
                self.assertEqual(len(packets), 7)
                bodies = []
                for packet in packets:
                    payload = bytes(packet[TCP].payload)
                    if b"Content-Length:" in payload:
                        headers, body = payload.split(b"\r\n\r\n", 1)
                        length = next(line.split(b":")[1] for line in headers.splitlines()
                                      if line.startswith(b"Content-Length:"))
                        self.assertEqual(int(length), len(body))
                        if headers.startswith(b"POST "):
                            bodies.append(json.loads(body))
                self.assertEqual(bodies, [{"username": "admin", "secret_flag": sample}])


if __name__ == "__main__":
    unittest.main()
