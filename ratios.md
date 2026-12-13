# Ratios the Shorts show

Computed from the takes the long video shows (`takes.md`, column "shown"), rounded to a whole number.

- Short 2, "565x faster": worked_at-graph run-6 median 41.794 ms / worked_at-graph-indexed run-6 median 0.074 ms = 564.8, shown as 565x.
- Short 2, node id 10000101 (Nimbus Analytics in the graph): `models.py` stores company nodes at `CO = 10_000_000` plus the company id (`CO + v`, line 101), and Nimbus Analytics' company id is 101 (`sample.json` `company_ids`).
- Long video V12, "919x slower" (shown as "Long video, 919x"): worked_at-doc run-4 median 127.748 ms / worked_at-rel run-4 median 0.139 ms = 919.1, shown as 919x.
