# Relational, document or graph? The test files

The video: https://youtu.be/J7EgiGehsu0

- `models.py`: invents 100,000 people (seed 42) and stores them three ways in SQLite: tables
  (`rel.db`), one JSON document per person (`doc.db`) and a graph as two tables (`graph.db`).
  `python3 -I models.py out 100000`
- `ask.py`: asks one question of one model the way the video shows it: the SQL, the query plan,
  the rows and the median of 7 timings. `python3 -I ask.py <rel|doc|graph|all>
  <profile|worked_at|near_rust|rename|index|reset>`
- `record.sh`: records every command the video shows, three times (`run-4` to `run-6`), with
  util-linux `script`; `summarize.py` writes `takes.md`, which lists every take and the one shown.
- `run-N/`: `log.txt` and `results.json` from models.py, and each take as `<take>.cmd`
  (the command), `<take>.out` (its output) and `<take>.tm` (when each piece of output appeared).
- `sample.json`: the rows the video draws (Dana, person 1, and the others named on screen).
- `live/`: the sqlite3 shell sessions the video plays (since V12): `live.sh` builds the data,
  then records each `sql/<name>.sql` run through the `sqlite3` command line (`-echo` prints the
  statement before its rows) as `<name>.cmd`, `.out` and `.tm`; `when.txt` says when (2026-12-11).
- `ratios.md`: the ratios shown on screen and how each was computed.

Machine: AMD Ryzen 9 9950X, Ubuntu 24.04 in WSL 2, SQLite 3.45.1 through Python 3.12.3; recorded
on 2026-12-01 with nothing else running (load average under 1.1, in `run-N/when.txt`). All
people and companies are invented.
