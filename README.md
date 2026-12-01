# Integer Time Window Audit

Audit existing observations in an inclusive integer-coordinate window with xarray. The report counts selected, present, and missing values and sums present values. Empty and all-NaN windows have a null sum. The audit uses synthetic examples and does not infer values for absent coordinate labels.

Install the dependencies in requirements.txt and run `python -B test_time_window.py -v`. Run `python -B check_mutation.py` to check that the tests catch an incorrect NaN count.

The study consumes the separately distributed xarray 2026.9.0 package. The reference source is [pydata/xarray at 2f3339b](https://github.com/pydata/xarray/commit/2f3339b20e6ea0e856a0b89a2c75b00ad275f080), distributed under Apache-2.0.
