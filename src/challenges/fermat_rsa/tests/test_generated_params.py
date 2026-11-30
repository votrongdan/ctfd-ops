import io
import math
import os
import sys
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import generator


def read_params(flag):
    with patch.dict(os.environ, {"FLAG": flag}):
        with zipfile.ZipFile(io.BytesIO(generator.generate_challenge())) as archive:
            assert archive.namelist() == ["params.txt"]
            lines = archive.read("params.txt").decode().splitlines()
    params = {}
    for line in lines:
        key, separator, value = line.partition(" = ")
        if separator:
            params[key] = int(value)
    return params


def recover_message(params):
    n, e, c = (params[key] for key in ("n", "e", "c"))
    mid = math.isqrt(n) + 1
    half_gap = math.isqrt(mid * mid - n)
    p, q = mid - half_gap, mid + half_gap
    assert p * q == n
    message = pow(c, pow(e, -1, (p - 1) * (q - 1)), n)
    return message.to_bytes((message.bit_length() + 7) // 8, "big").decode()


class GeneratedParamsTests(unittest.TestCase):
    def test_incompatible_primes_in_both_positions(self):
        # 917519 is prime and 917519 - 1 is divisible by 65537.
        with patch.object(generator, "getPrime", side_effect=[917519, 917513]) as choose:
            params = read_params("A")
        self.assertEqual(choose.call_count, 2)
        self.assertEqual(params["n"], 917513 * 917549)
        self.assertEqual(recover_message(params), "A")

    def test_dynamic_flag_round_trip(self):
        for flag in ("flag{01234567-89ab-cdef-0123-456789abcdef}", "é" * 80):
            with self.subTest(length=len(flag.encode())):
                self.assertEqual(recover_message(read_params(flag)), flag)


if __name__ == "__main__":
    unittest.main()
