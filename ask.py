"""Asks one of the test's questions of one model, the way the video shows it.

Usage: python3 -I ask.py <rel|doc|graph|all> <profile|worked_at|near_rust|rename|index|reset> [--db out]

Prints the SQL (from models.py's Q, unchanged), the query plan, the rows and the median of 7
timings, every line under 64 columns. `near_rust` also prints the rows each recursive pass
adds. `rename` runs the three renames on a copy of the files, so every take starts from the same
state. models.py ends by renaming the company and indexing the graph's company names; `reset`
undoes both, so the takes start from the state the questions were first asked in, and `index`
creates the graph's name index again for its second worked_at take.
"""
import ast, os, shutil, sqlite3, statistics, sys, tempfile, textwrap, time

HERE = os.path.dirname(os.path.abspath(__file__))
WIDTH, RUNS = 60, 7

# models.py's own definitions of the companies and the questions, without generating the data
src = ast.parse(open(os.path.join(HERE, "models.py")).read())
keep = {"WORDS", "KINDS", "companies", "target_co", "Q"}
ns = {}
for node in src.body:
    if isinstance(node, ast.Assign) and {getattr(t, "id", "") for t in node.targets} & keep:
        exec(compile(ast.Module([node], []), "models.py", "exec"), ns)
Q, TARGET = ns["Q"], ns["target_co"]
FILES = {"rel": "rel.db", "doc": "doc.db", "graph": "graph.db"}
NAME_INDEX = "create index n_name on nodes(label, props ->> 'name')"


def wrap(text, first="", rest="  "):
    lines = []
    for k, part in enumerate(text.split("\n")):
        lines += textwrap.wrap(" ".join(part.split()), WIDTH,
                               initial_indent=first if not lines else rest, subsequent_indent=rest)
    return lines


def say(lines):
    for line in lines:
        print(line, flush=True)


def ask(model, q, db_dir):
    sql, args = Q[q][model]
    db = sqlite3.connect(os.path.join(db_dir, FILES[model]))
    say(wrap(sql))
    plan = [r[3] for r in db.execute("explain query plan " + sql, args)]
    for k, step in enumerate(plan):
        say(wrap(step, "plan  " if k == 0 else "      ", "        "))
    times, rows = [], None
    for _ in range(RUNS):
        t = time.perf_counter(); rows = db.execute(sql, args).fetchall()
        times.append((time.perf_counter() - t) * 1000)
    first = textwrap.wrap(str(rows[0]) if rows else "none", WIDTH - 6)
    say([f"rows  {len(rows)}"] + ["first " + first[0]] + ["      " + x for x in first[1:3]])
    if q == "near_rust":
        cte = sql.split("\n select count")[0]
        per = db.execute(cte + " select depth, count(*) from near group by depth order by depth",
                         args).fetchall()
        say(["pass  " + "  ".join(f"{d}:{n}" for d, n in per)])
    say([f"time  median {statistics.median(times):.3f} ms",
         f"      ({RUNS} runs, min {min(times):.3f}, max {max(times):.3f})"])


def rename(db_dir):
    new = TARGET + " Inc"
    copy = tempfile.mkdtemp(dir=db_dir, prefix="copy-")
    try:
        for f in FILES.values():
            shutil.copy(os.path.join(db_dir, f), copy)
        dbs = {m: sqlite3.connect(os.path.join(copy, f)) for m, f in FILES.items()}
        print(f"rename '{TARGET}' -> '{new}'", flush=True)
        work = {
            "relational": ("rel", "update companies set name = ? where name = ?", (new, TARGET)),
            "graph": ("graph", "update nodes set props = json_set(props, '$.name', ?) "
                      "where label = 'Company' and props ->> 'name' = ?", (new, TARGET)),
            "document": ("doc", """update profiles set doc = json_set(doc, '$.positions',
   (select json_group_array(case when e.value ->> 'company' = :old then json_set(e.value, '$.company', :new) else json(e.value) end order by e.key)
    from json_each(doc, '$.positions') e))
 where exists (select 1 from json_each(doc, '$.positions') e where e.value ->> 'company' = :old)""",
                         {"old": TARGET, "new": new}),
        }
        for label, (m, sql, args) in work.items():
            t = time.perf_counter(); n = dbs[m].execute(sql, args).rowcount; dbs[m].commit()
            ms = (time.perf_counter() - t) * 1000
            extra = ""
            if m == "doc":
                size = dbs[m].execute("""select sum(length(doc)) from profiles p where exists
  (select 1 from json_each(p.doc, '$.positions') e where e.value ->> 'company' = ?)""",
                                      (new,)).fetchone()[0]
                extra = f" ({size} bytes of JSON)"
            print(f"{label + ':':12}{n} row{'s' if n != 1 else ''}{extra}, {ms:.3f} ms", flush=True)
        for d in dbs.values():
            d.close()
    finally:
        shutil.rmtree(copy)


def main():
    argv = sys.argv[1:]
    db_dir = os.path.join(HERE, "out")
    if "--db" in argv:
        k = argv.index("--db"); db_dir = argv[k + 1]; del argv[k:k + 2]
    model, q = argv
    if q == "rename":
        return rename(db_dir)
    if q == "index":
        db = sqlite3.connect(os.path.join(db_dir, FILES["graph"]))
        t = time.perf_counter(); db.execute(NAME_INDEX); db.execute("analyze"); db.commit()
        say(wrap(NAME_INDEX)); say([f"done in {(time.perf_counter() - t) * 1000:.0f} ms"])
        return
    if q == "reset":
        old, new = TARGET + " Inc", TARGET
        for m, sql in (("rel", "update companies set name = :new where name = :old"),
                       ("graph", "update nodes set props = json_set(props, '$.name', :new) "
                                 "where label = 'Company' and props ->> 'name' = :old"),
                       ("doc", """update profiles set doc = json_set(doc, '$.positions',
   (select json_group_array(case when e.value ->> 'company' = :old then json_set(e.value, '$.company', :new) else json(e.value) end order by e.key)
    from json_each(doc, '$.positions') e))
 where exists (select 1 from json_each(doc, '$.positions') e where e.value ->> 'company' = :old)""")):
            db = sqlite3.connect(os.path.join(db_dir, FILES[m]))
            n = db.execute(sql, {"old": old, "new": new}).rowcount
            if m == "graph":
                db.execute("drop index if exists n_name"); db.execute("analyze")
            db.commit(); db.close()
            print(f"{m}: {n} renamed back to '{new}'")
        return
    for m in (FILES if model == "all" else [model]):
        ask(m, q, db_dir)


main()
