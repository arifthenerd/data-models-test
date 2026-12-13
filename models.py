"""One invented professional network, stored three ways in SQLite, asked the same questions.

Usage: python3 -I models.py <out_dir> [people]
Writes rel.db, doc.db, graph.db, results.json and a log of every query, plan and timing.
Data is generated from a fixed seed; no real person is in it.
"""
import json, os, platform, random, sqlite3, statistics, sys, time

OUT = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 100_000
RUNS = 7
rng = random.Random(42)

FIRST = ["Dana", "Lee", "Sam", "Noa", "Kai", "Ira", "Remy", "Tal", "Avi", "Jo", "Max", "Eli"]
LAST = ["Example", "Sample", "Placeholder", "Testcase", "Fixture", "Mockford", "Stubbs", "Dummy"]
WORDS = ["Blue", "Iron", "Quiet", "Nimbus", "Cedar", "Orbit", "Delta", "Lumen", "Pine", "Atlas",
         "Copper", "Signal", "Harbor", "Vector", "Maple", "Quartz", "Echo", "Summit", "Willow", "Pixel"]
KINDS = ["Labs", "Systems", "Data", "Works", "Cloud", "Analytics", "Software", "Networks", "Logic", "Devices"]
SKILLS = ["Rust", "Go", "Python", "TypeScript", "Java", "Kotlin", "C++", "SQL", "PostgreSQL", "SQLite",
          "Kafka", "Kubernetes", "Terraform", "React", "GraphQL", "Spark", "Redis", "Linux", "AWS", "GCP",
          "Azure", "Docker", "MongoDB", "Neo4j", "Elixir", "Haskell", "Scala", "Swift", "Ruby", "PHP"]
TITLES = ["Software Engineer", "Senior Engineer", "Staff Engineer", "Data Engineer", "SRE",
          "Engineering Manager", "Architect", "Backend Developer", "Frontend Developer", "CTO"]

# ---- generate the network once -------------------------------------------------------------
companies = sorted({f"{a} {b}" for a in WORDS for b in KINDS})  # 200 companies
weights = [1 / (i + 1) for i in range(len(companies))]  # a few big employers, a long tail
people = []
for pid in range(1, N + 1):
    name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
    year, positions = rng.randint(2000, 2016), []
    for _ in range(rng.randint(1, 4)):
        span = rng.randint(1, 4)
        positions.append({"company": rng.choices(companies, weights)[0], "title": rng.choice(TITLES),
                          "start": year, "end": min(year + span, 2026)})
        year += span
    people.append({"id": pid, "name": name, "headline": positions[-1]["title"],
                   "positions": positions, "skills": sorted(rng.sample(SKILLS, rng.randint(2, 6)))})
people[0]["name"] = "Dana Example"
edges = set()
for pid in range(1, N + 1):
    for _ in range(10):  # about 20 connections each, stored both ways
        other = rng.randint(1, N)
        if other != pid:
            edges.add((pid, other)); edges.add((other, pid))
friends = {}
for a, b in edges:
    friends.setdefault(a, []).append(b)
for p in people:
    p["connections"] = sorted(friends.get(p["id"], []))

log = open(os.path.join(OUT, "log.txt"), "w")
def say(*a):
    print(*a); print(*a, file=log); log.flush()

def fresh(name):
    path = os.path.join(OUT, name)
    for s in ("", "-wal", "-shm"):
        if os.path.exists(path + s): os.remove(path + s)
    db = sqlite3.connect(path); db.execute("pragma journal_mode=wal")
    return db, path

# ---- relational -----------------------------------------------------------------------------
rel, rel_path = fresh("rel.db")
rel.executescript("""
create table companies(id integer primary key, name text unique not null);
create table people(id integer primary key, name text not null, headline text);
create table positions(person_id integer references people, company_id integer references companies,
                       title text, start_year int, end_year int);
create table skills(id integer primary key, name text unique not null);
create table person_skills(person_id integer references people, skill_id integer references skills,
                           primary key(person_id, skill_id)) without rowid;
create table connections(a integer references people, b integer references people,
                         primary key(a, b)) without rowid;
""")
cid = {c: i + 1 for i, c in enumerate(companies)}; sid = {s: i + 1 for i, s in enumerate(SKILLS)}
rel.executemany("insert into companies values(?,?)", [(v, k) for k, v in cid.items()])
rel.executemany("insert into skills values(?,?)", [(v, k) for k, v in sid.items()])
rel.executemany("insert into people values(?,?,?)", [(p["id"], p["name"], p["headline"]) for p in people])
rel.executemany("insert into positions values(?,?,?,?,?)", [(p["id"], cid[x["company"]], x["title"], x["start"], x["end"]) for p in people for x in p["positions"]])
rel.executemany("insert into person_skills values(?,?)", [(p["id"], sid[s]) for p in people for s in p["skills"]])
rel.executemany("insert into connections values(?,?)", sorted(edges))
rel.executescript("create index pos_person on positions(person_id); create index pos_company on positions(company_id);"
                  "create index ps_skill on person_skills(skill_id); analyze;")
rel.commit()

# ---- document -------------------------------------------------------------------------------
doc, doc_path = fresh("doc.db")
doc.execute("create table profiles(id integer primary key, doc text not null check(json_valid(doc)))")
doc.executemany("insert into profiles values(?,?)", [(p["id"], json.dumps({k: v for k, v in p.items() if k != "id"})) for p in people])
doc.execute("analyze"); doc.commit()

# ---- graph (a property graph in two tables) -------------------------------------------------
gr, gr_path = fresh("graph.db")
gr.executescript("""
create table nodes(id integer primary key, label text not null, props text);
create table edges(src integer not null, type text not null, dst integer not null, props text);
""")
CO, SK = 10_000_000, 20_000_000  # id ranges for company and skill nodes
gr.executemany("insert into nodes values(?,?,?)", [(p["id"], "Person", json.dumps({"name": p["name"], "headline": p["headline"]})) for p in people])
gr.executemany("insert into nodes values(?,?,?)", [(CO + v, "Company", json.dumps({"name": k})) for k, v in cid.items()])
gr.executemany("insert into nodes values(?,?,?)", [(SK + v, "Skill", json.dumps({"name": k})) for k, v in sid.items()])
gr.executemany("insert into edges values(?,?,?,?)", [(p["id"], "WORKED_AT", CO + cid[x["company"]], json.dumps({"title": x["title"], "start": x["start"], "end": x["end"]})) for p in people for x in p["positions"]])
gr.executemany("insert into edges values(?,?,?,null)", [(p["id"], "HAS_SKILL", SK + sid[s]) for p in people for s in p["skills"]])
gr.executemany("insert into edges values(?,?,?,null)", [(a, "KNOWS", b) for a, b in sorted(edges)])
gr.executescript("create index e_out on edges(src, type, dst); create index e_in on edges(dst, type, src);"
                 "create index n_label on nodes(label); analyze;")
gr.commit()

# ---- the questions --------------------------------------------------------------------------
target_co = companies[len(companies) // 2]  # a mid-sized employer
Q = {
 "profile": {
  "rel": ("""select json_object('name', p.name, 'headline', p.headline,
   'positions', (select json_group_array(json_object('company', c.name, 'title', x.title, 'start', x.start_year, 'end', x.end_year))
                 from positions x join companies c on c.id = x.company_id where x.person_id = p.id),
   'skills', (select json_group_array(s.name order by s.name) from person_skills ps join skills s on s.id = ps.skill_id where ps.person_id = p.id))
 from people p where p.id = ?""", (1,)),
  "doc": ("select doc from profiles where id = ?", (1,)),
  "graph": ("""select n.label, e.type, n.props, e.props from edges e join nodes n on n.id = e.dst
 where e.src = ? and e.type in ('WORKED_AT', 'HAS_SKILL')""", (1,)),
 },
 "worked_at": {
  "rel": ("""select distinct x.person_id from positions x join companies c on c.id = x.company_id
 where c.name = ? order by 1""", (target_co,)),
  "doc": ("""select distinct p.id from profiles p, json_each(p.doc, '$.positions') e
 where e.value ->> 'company' = ? order by 1""", (target_co,)),
  "graph": ("""select distinct e.src from nodes c join edges e on e.dst = c.id and e.type = 'WORKED_AT'
 where c.label = 'Company' and c.props ->> 'name' = ? order by 1""", (target_co,)),
 },
 "near_rust": {
  "rel": ("""with recursive near(id, depth) as (select ?, 0
   union select c.b, n.depth + 1 from near n join connections c on c.a = n.id where n.depth < 3)
 select count(distinct n.id) from near n join person_skills ps on ps.person_id = n.id
 join skills s on s.id = ps.skill_id where s.name = 'Rust' and n.id <> 1""", (1,)),
  "doc": ("""with recursive near(id, depth) as (select ?, 0
   union select f.value, n.depth + 1 from near n join profiles p on p.id = n.id, json_each(p.doc, '$.connections') f
   where n.depth < 3)
 select count(distinct n.id) from near n join profiles p on p.id = n.id
 where exists (select 1 from json_each(p.doc, '$.skills') s where s.value = 'Rust') and n.id <> 1""", (1,)),
  "graph": ("""with recursive near(id, depth) as (select ?, 0
   union select e.dst, n.depth + 1 from near n join edges e on e.src = n.id and e.type = 'KNOWS' where n.depth < 3)
 select count(distinct n.id) from near n join edges h on h.src = n.id and h.type = 'HAS_SKILL'
 and h.dst = (select id from nodes where label = 'Skill' and props ->> 'name' = 'Rust') where n.id <> 1""", (1,)),
 },
}
DBS = {"rel": rel, "doc": doc, "graph": gr}

def timed(db, sql, args):
    times, rows = [], None
    for _ in range(RUNS):
        t = time.perf_counter(); rows = db.execute(sql, args).fetchall(); times.append(time.perf_counter() - t)
    return rows, times

results = {"sqlite": sqlite3.sqlite_version, "python": platform.python_version(), "people": N,
           "companies": len(companies), "connections_stored": len(edges), "runs": RUNS,
           "target_company": target_co, "queries": {}, "rename": {}, "sizes_mb": {}}
say(f"SQLite {sqlite3.sqlite_version}, Python {platform.python_version()}, {platform.platform()}")
say(f"{N} people, {len(companies)} companies, {len(edges)} stored connection rows, {RUNS} runs each\n")
for q, by_model in Q.items():
    results["queries"][q] = {}
    answers = {}
    for m, (sql, args) in by_model.items():
        db = DBS[m]
        plan = [r[3] for r in db.execute("explain query plan " + sql, args)]
        rows, times = timed(db, sql, args)
        answers[m] = rows
        med = statistics.median(times) * 1000
        results["queries"][q][m] = {"median_ms": round(med, 3), "min_ms": round(min(times) * 1000, 3),
                                    "max_ms": round(max(times) * 1000, 3), "rows": len(rows), "plan": plan,
                                    "sql": " ".join(sql.split())}
        say(f"== {q} / {m}: median {med:.3f} ms (min {min(times)*1000:.3f}, max {max(times)*1000:.3f}), {len(rows)} rows")
        say("   plan: " + " | ".join(plan))
        say("   first row: " + str(rows[0])[:300] if rows else "   (no rows)")
    if q != "profile":
        same = answers["rel"] == answers["doc"] == answers["graph"]
        results["queries"][q]["same_answer"] = same
        say(f"   same answer in all three: {same}\n")
        if q == "worked_at":
            answers_worked_at = answers["rel"]
    else:
        say("")

# ---- what went wrong in the graph version: the company name has no index --------------------
sql, args = Q["worked_at"]["graph"]
gr.execute("create index n_name on nodes(label, props ->> 'name')"); gr.execute("analyze"); gr.commit()
plan = [r[3] for r in gr.execute("explain query plan " + sql, args)]
rows, times = timed(gr, sql, args)
med = statistics.median(times) * 1000
results["graph_fix"] = {"index": "create index n_name on nodes(label, props ->> 'name')",
                        "median_ms": round(med, 3), "min_ms": round(min(times) * 1000, 3),
                        "max_ms": round(max(times) * 1000, 3), "rows": len(rows), "plan": plan,
                        "same_answer": rows == answers_worked_at}
say("== worked_at / graph after: create index n_name on nodes(label, props ->> 'name')")
say(f"   median {med:.3f} ms (min {min(times)*1000:.3f}, max {max(times)*1000:.3f}), {len(rows)} rows, same answer: {rows == answers_worked_at}")
say("   plan: " + " | ".join(plan) + "\n")

# ---- rename one company: how much gets rewritten --------------------------------------------
new = target_co + " Inc"
def rename(db, sql, args):
    t = time.perf_counter(); cur = db.execute(sql, args); n = cur.rowcount; db.commit()
    return n, (time.perf_counter() - t) * 1000
pages_before = {m: d.execute("pragma page_count").fetchone()[0] for m, d in DBS.items()}
n_rel, t_rel = rename(rel, "update companies set name = ? where name = ?", (new, target_co))
n_gr, t_gr = rename(gr, "update nodes set props = json_set(props, '$.name', ?) where label = 'Company' and props ->> 'name' = ?", (new, target_co))
n_doc, t_doc = rename(doc, """update profiles set doc = json_set(doc, '$.positions',
   (select json_group_array(case when e.value ->> 'company' = :old then json_set(e.value, '$.company', :new) else json(e.value) end order by e.key)
    from json_each(doc, '$.positions') e))
 where exists (select 1 from json_each(doc, '$.positions') e where e.value ->> 'company' = :old)""", {"old": target_co, "new": new})
doc_bytes = doc.execute("""select sum(length(doc)) from profiles p where exists
  (select 1 from json_each(p.doc, '$.positions') e where e.value ->> 'company' = ?)""", (new,)).fetchone()[0]
results["rename"] = {"from": target_co, "to": new,
                     "rel": {"rows": n_rel, "ms": round(t_rel, 3)},
                     "graph": {"rows": n_gr, "ms": round(t_gr, 3)},
                     "doc": {"rows": n_doc, "ms": round(t_doc, 3), "bytes_rewritten": doc_bytes}}
say(f"== rename '{target_co}' -> '{new}'")
say(f"   relational: {n_rel} row, {t_rel:.3f} ms")
say(f"   graph:      {n_gr} row, {t_gr:.3f} ms")
say(f"   document:   {n_doc} rows ({doc_bytes} bytes of JSON rewritten), {t_doc:.3f} ms\n")

for m, (d, path) in {"rel": (rel, rel_path), "doc": (doc, doc_path), "graph": (gr, gr_path)}.items():
    d.execute("pragma wal_checkpoint(truncate)"); d.close()
    results["sizes_mb"][m] = round(os.path.getsize(path) / 1e6, 1)
say("file sizes (MB): " + json.dumps(results["sizes_mb"]))
json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
