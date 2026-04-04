"""Tests for PHP serialize codec."""

import unittest

from convert.php_serialize_codec import (
    ParseLimits,
    PhpSerializeError,
    dumps,
    loads,
    loads_bytes,
)


class TestPhpSerializeCodec(unittest.TestCase):
    def test_round_trip_scalars(self) -> None:
        for v in (None, True, False, 0, -1, 42, 3.5, "", "hi", "émoji"):
            with self.subTest(v=v):
                self.assertEqual(loads(dumps(v)), v)

    def test_round_trip_list(self) -> None:
        data = [1, "a", None, [2, 3]]
        self.assertEqual(loads(dumps(data)), data)

    def test_round_trip_dict(self) -> None:
        data = {"a": 1, "b": [2, 3]}
        self.assertEqual(loads(dumps(data)), data)

    def test_loads_bytes(self) -> None:
        b = dumps([1, 2]).encode("latin-1")
        self.assertEqual(loads_bytes(b), [1, 2])

    def test_payload_too_large(self) -> None:
        lim = ParseLimits(max_bytes=3)
        with self.assertRaises(PhpSerializeError) as ctx:
            loads_bytes(b"i:1;", limits=lim)
        self.assertIn("too large", str(ctx.exception).lower())

    def test_nesting_too_deep(self) -> None:
        lim = ParseLimits(max_nesting_depth=4)
        inner = b"i:1;"
        for _ in range(12):
            inner = b"a:1:{i:0;" + inner + b"}"
        with self.assertRaises(PhpSerializeError) as ctx:
            loads_bytes(inner, limits=lim)
        self.assertIn("nesting", str(ctx.exception).lower())

    def test_array_pair_count_limit(self) -> None:
        lim = ParseLimits(max_pairs_per_array=3)
        with self.assertRaises(PhpSerializeError) as ctx:
            loads_bytes(b"a:4:{i:0;i:0;i:1;i:0;i:2;i:0;i:3;i:0;}", limits=lim)
        self.assertIn("array", str(ctx.exception).lower())


if __name__ == "__main__":
    unittest.main()
