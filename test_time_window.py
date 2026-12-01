"""Bounded synthetic contract tests; network access is forbidden."""

import json
import socket
import unittest
from unittest.mock import patch

from time_window import audit_json, audit_window


class WindowTests(unittest.TestCase):
    def test_required_windows(self):
        times, values = [0, 1, 2, 3], [1, float("nan"), 3, 4]
        cases = [
            (1, 3, {"count": 3, "present": 2, "missing": 1, "sum": 7, "status": "ok"}),
            (0, 0, {"count": 1, "present": 1, "missing": 0, "sum": 1, "status": "ok"}),
            (5, 8, {"count": 0, "present": 0, "missing": 0, "sum": None, "status": "ok"}),
            (1, 1, {"count": 1, "present": 0, "missing": 1, "sum": None, "status": "ok"}),
            (-5, -1, {"count": 0, "present": 0, "missing": 0, "sum": None, "status": "ok"}),
        ]
        for start, end, expected in cases:
            with self.subTest(start=start, end=end):
                self.assertEqual(audit_window(times, values, start, end), expected)
                encoded = audit_json(times, values, start, end)
                self.assertEqual(json.loads(encoded), expected)
                self.assertNotIn("NaN", encoded)
        self.assertEqual(audit_json(times, values, 1, 3),
                         '{"count":3,"present":2,"missing":1,"sum":7,"status":"ok"}')
        self.assertEqual(times, [0, 1, 2, 3])
        self.assertEqual(values[0::2], [1, 3])

    def test_coordinate_labels_not_positions_or_generated_grid(self):
        self.assertEqual(audit_window([-10, 5, 100], [2, 3, 4], 0, 99),
                         {"count": 1, "present": 1, "missing": 0, "sum": 3, "status": "ok"})

    def test_large_integer_coordinate_identity(self):
        # Implicit float conversion merges these distinct labels above int64.
        label = 2 ** 63 + 1
        self.assertEqual(audit_window([0, label - 1, label], [1, 2, 3], label, label),
                         {"count": 1, "present": 1, "missing": 0, "sum": 3, "status": "ok"})
        self.assertEqual(audit_window([0, label], [1, 3], 1, label + 10)["sum"], 3)
        self.assertEqual(audit_window([0, label], [1, 3], 1, label - 1)["count"], 0)

    def test_empty_and_all_nan(self):
        for times, values, expected in [
            ([], [], (0, 0, 0)),
            ([0, 1], [float("nan"), float("nan")], (2, 0, 2)),
        ]:
            report = audit_window(times, values, 0, 1)
            self.assertEqual((report["count"], report["present"], report["missing"]), expected)
            self.assertIsNone(report["sum"])

    def test_size_boundary_and_negative_fractional_values(self):
        self.assertEqual(audit_window(list(range(1000)), [1] * 1000, 0, 999)["sum"], 1000)
        self.assertEqual(audit_window([0, 1], [-1.5, 0.25], 0, 1)["sum"], -1.25)

    def test_invalid_inputs(self):
        cases = [
            ([0, 0], [1, 2], 0, 1), ([1, 0], [1, 2], 0, 1),
            ([False], [1], 0, 1), ([0.0], [1], 0, 1),
            (["0"], [1], 0, 1), ([0], [True], 0, 1),
            ([0], [float("inf")], 0, 1), ([0], [-float("inf")], 0, 1),
            ([0], ["1"], 0, 1), ([0], [None], 0, 1),
            ([0], [1j], 0, 1), ([0], [1], 1, 0),
            ([0], [1], 0.0, 1), ([0], [1], 0, True),
            ([0], [1], "0", 1), ([0], [], 0, 1),
            (None, [], 0, 1), ([0], None, 0, 1),
            (list(range(1001)), [1] * 1001, 0, 1000),
            ([0], [10 ** 400], 0, 1),
            ([0, 1], [1e308, 1e308], 0, 1),
        ]
        for args in cases:
            with self.subTest(args=str(args)[:100]):
                self.assertEqual(audit_window(*args),
                                 {"status": "error", "error": "invalid_input"})
                self.assertEqual(audit_json(*args),
                                 '{"status":"error","error":"invalid_input"}')


if __name__ == "__main__":
    with patch.object(socket, "socket", side_effect=AssertionError("network forbidden")), \
         patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")), \
         patch.object(socket, "getaddrinfo", side_effect=AssertionError("network forbidden")):
        unittest.main()
