"""Run the same contract against an in-memory NaN-as-present mutant."""

from pathlib import Path
import io
import socket
import unittest
from unittest.mock import patch

import test_time_window

source = Path("time_window.py").read_text(encoding="utf-8")
original = "present = int(window.count().item())"
assert source.count(original) == 1
mutant = source.replace(original, "present = count")
namespace = {"__name__": "mutant"}
exec(compile(mutant, "<NaN-as-present mutant>", "exec"), namespace)
stream = io.StringIO()
with patch.object(test_time_window, "audit_window", namespace["audit_window"]), \
     patch.object(test_time_window, "audit_json", namespace["audit_json"]), \
     patch.object(socket, "socket", side_effect=AssertionError("network forbidden")), \
     patch.object(socket, "create_connection", side_effect=AssertionError("network forbidden")), \
     patch.object(socket, "getaddrinfo", side_effect=AssertionError("network forbidden")):
    result = unittest.TextTestRunner(stream=stream).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(test_time_window.WindowTests))
print(stream.getvalue())
assert result.failures, "Mutation survived: required NaN completeness regression is missing"
assert any("test_required_windows" in str(test) for test, _ in result.failures)
print("PASS: NaN-as-present mutation killed by required-window assertions")
