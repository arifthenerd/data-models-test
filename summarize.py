"""Writes takes.md: every recorded take of run-4 to run-6 (record.sh), its median, which take of
three the video shows (the middle one), and the take's whole output.

Usage: python3 -I summarize.py
"""
import os, re, statistics

HERE = os.path.dirname(os.path.abspath(__file__))
RUNS = ["run-4", "run-5", "run-6"]
TAKES = ["profile-rel", "profile-doc", "profile-graph", "worked_at-rel", "worked_at-doc",
         "worked_at-graph", "worked_at-graph-indexed", "near_rust-rel", "near_rust-doc",
         "near_rust-graph", "rename", "index", "build"]


def output(run, take):
    text = open(os.path.join(HERE, run, take + ".out"), errors="replace").read()
    return [l for l in text.splitlines() if not l.startswith(("Script started", "Script done"))]


def median(lines):
    for l in lines:
        m = re.match(r"time  median ([\d.]+) ms", l)
        if m:
            return float(m.group(1))
    return None


out = ["# Recorded takes, runs 4 to 6", "",
       "Each take is `script --log-timing` of one command (record.sh); times are the median of 7",
       "runs inside the take. The video shows the middle take of three for each command (the",
       "rename: the middle by its document time).", "",
       "| take | run-4 | run-5 | run-6 | shown |", "| --- | --- | --- | --- | --- |"]
shown = {}
for take in TAKES:
    meds = {r: median(output(r, take)) for r in RUNS}
    if None in meds.values():
        if take == "rename":
            vals = {r: [float(x) for x in re.findall(r"([\d.]+) ms", "\n".join(output(r, take)))]
                    for r in RUNS}
            mid = sorted(RUNS, key=lambda r: vals[r][2])[1]
            out.append(f"| rename (rel, graph, doc ms) | {' | '.join(str(vals[r]) for r in RUNS)} | {mid} |")
        else:
            mid = "run-4"
            out.append(f"| {take} | | | | {mid} |")
        shown[take] = mid
        continue
    mid = sorted(RUNS, key=lambda r: (meds[r], r))[1]
    shown[take] = mid
    out.append(f"| {take} | {' | '.join(f'{meds[r]:.3f}' for r in RUNS)} | {mid} {meds[mid]:.3f} |")
out += ["", "## The takes shown", ""]
for take in TAKES:
    out += [f"### {take} ({shown[take]})", "", "```",
            open(os.path.join(HERE, shown[take], take + ".cmd")).read().strip(),
            *output(shown[take], take), "```", ""]
open(os.path.join(HERE, "takes.md"), "w").write("\n".join(out))
print("\n".join(out[:22]))
