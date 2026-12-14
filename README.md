# SLO Calculator

This CLI measures a request-based reliability target from exported counts. It adds successes and total requests before calculating the rate, so a quiet hour doesn't outweigh a busy one.

Run with Python 3.11 or later; no dependencies:

    python slo.py sample.csv --target 99.9
    python -m unittest discover -v

The sample has 2,201 requests and three failures. A 99.9% target allows two failed requests at that volume, so the report shows one request over budget and exits with status 1. A met target exits 0, invalid input exits 2, and no traffic exits 3. The burn ratio compares the observed bad-request fraction to the budget fraction (1.0 is exactly the budget rate).

Supply disjoint intervals with ISO timestamps and explicit timezone offsets. Duplicate timestamps are rejected. Optional `--start` is inclusive and `--end` is exclusive. This is a retrospective count report, not a live alerting policy.

**Try it:** Add a fourth row with 1,000 successful requests and see why the error budget expands even though the failure count stays the same.
