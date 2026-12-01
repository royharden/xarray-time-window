"""Audit existing observations in an inclusive integer-coordinate window."""

import json
import math
from bisect import bisect_left, bisect_right

import numpy as np
import xarray as xr


def audit_window(times, values, start, end):
    """Accept lists/tuples of <=1000 times and real values (NaN allowed).

    Count means selected coordinate entries, not every integer between bounds.
    No absent coordinates are generated or imputed. Inputs are never changed.
    Values must be representable as float64; an overflowing sum is an error.
    """
    error = {"status": "error", "error": "invalid_input"}
    if type(start) is not int or type(end) is not int or start > end:
        return error
    if not isinstance(times, (list, tuple)) or not isinstance(values, (list, tuple)):
        return error
    if len(times) != len(values) or len(times) > 1000:
        return error
    if any(type(time) is not int for time in times):
        return error
    if any(left >= right for left, right in zip(times, times[1:])):
        return error
    if any(type(value) not in (int, float) for value in values):
        return error
    try:
        numeric = np.asarray(values, dtype=np.float64)
    except (ValueError, OverflowError):
        return error
    if np.isinf(numeric).any():
        return error

    # Preserve exact integer labels even outside int64; implicit coercion can
    # merge adjacent large integers into the same float64 coordinate.
    native_ints = all(-(2 ** 63) <= time < 2 ** 63 for time in times)
    array = xr.DataArray(numeric, dims=["time"], coords={
        "time": np.asarray(times, dtype=np.int64 if native_ints else object)})
    # Object indexes preserve arbitrary-size ints but pandas does not accept
    # absent integer slice bounds on them. Snap to existing labels, preserving
    # the requested inclusive window, and still select through xarray labels.
    if native_ints:
        window = array.sel(time=slice(start, end))
    else:
        left, right = bisect_left(times, start), bisect_right(times, end)
        if left == right:
            window = array.isel(time=slice(0, 0)).sel(time=slice(None, None))
        else:
            window = array.sel(time=slice(times[left], times[right - 1]))
    count = int(window.sizes["time"])
    present = int(window.count().item())
    total = None
    if present:
        with np.errstate(over="ignore", invalid="ignore"):
            total = float(window.sum(skipna=True).item())
        if not math.isfinite(total):
            return error
        if total.is_integer():
            total = int(total)
    return {"count": count, "present": present, "missing": count - present,
            "sum": total, "status": "ok"}


def audit_json(times, values, start, end):
    """Return strict compact JSON; missing sums are null, never NaN."""
    return json.dumps(audit_window(times, values, start, end),
                      allow_nan=False, separators=(",", ":"))


if __name__ == "__main__":
    print(audit_json([0, 1, 2, 3], [1, float("nan"), 3, 4], 1, 3))
