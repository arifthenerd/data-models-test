# Recorded takes, runs 4 to 6

Each take is `script --log-timing` of one command (record.sh); times are the median of 7
runs inside the take. The video shows the middle take of three for each command (the
rename: the middle by its document time).

| take | run-4 | run-5 | run-6 | shown |
| --- | --- | --- | --- | --- |
| profile-rel | 0.005 | 0.005 | 0.005 | run-5 0.005 |
| profile-doc | 0.002 | 0.002 | 0.002 | run-5 0.002 |
| profile-graph | 0.008 | 0.017 | 0.007 | run-4 0.008 |
| worked_at-rel | 0.139 | 0.140 | 0.125 | run-4 0.139 |
| worked_at-doc | 127.748 | 130.739 | 127.627 | run-4 127.748 |
| worked_at-graph | 41.298 | 43.188 | 41.794 | run-6 41.794 |
| worked_at-graph-indexed | 0.077 | 0.074 | 0.074 | run-6 0.074 |
| near_rust-rel | 4.190 | 4.386 | 4.249 | run-6 4.249 |
| near_rust-doc | 12.161 | 12.238 | 12.117 | run-4 12.161 |
| near_rust-graph | 4.790 | 4.944 | 4.773 | run-4 4.790 |
| rename (rel, graph, doc ms) | [7.642, 7.271, 148.384] | [7.503, 7.174, 146.764] | [7.431, 7.183, 147.289] | run-6 |
| index | | | | run-4 |
| build | | | | run-4 |

## The takes shown

### profile-rel (run-5)

```
$ python3 -I ask.py rel profile
select json_object('name', p.name, 'headline', p.headline,
  'positions', (select
  json_group_array(json_object('company', c.name, 'title',
  x.title, 'start', x.start_year, 'end', x.end_year))
  from positions x join companies c on c.id = x.company_id
  where x.person_id = p.id),
  'skills', (select json_group_array(s.name order by s.name)
  from person_skills ps join skills s on s.id = ps.skill_id
  where ps.person_id = p.id))
  from people p where p.id = ?
plan  SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
      CORRELATED SCALAR SUBQUERY 1
      SEARCH x USING INDEX pos_person (person_id=?)
      SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
      CORRELATED SCALAR SUBQUERY 2
      USE TEMP B-TREE FOR json_group_array(ORDER BY)
      SEARCH ps USING PRIMARY KEY (person_id=?)
      SEARCH s USING INTEGER PRIMARY KEY (rowid=?)
rows  1
first ('{"name":"Dana Example","headline":"Data
      Engineer","positions":[{"company":"Atlas
      Cloud","title":"Senior
time  median 0.005 ms
      (7 runs, min 0.005, max 0.084)

```

### profile-doc (run-5)

```
$ python3 -I ask.py doc profile
select doc from profiles where id = ?
plan  SEARCH profiles USING INTEGER PRIMARY KEY (rowid=?)
rows  1
first ('{"name": "Dana Example", "headline": "Data
      Engineer", "positions": [{"company": "Atlas Cloud",
      "title": "Senior Engineer", "start": 2000, "end":
time  median 0.002 ms
      (7 runs, min 0.002, max 0.026)

```

### profile-graph (run-4)

```
$ python3 -I ask.py graph profile
select n.label, e.type, n.props, e.props from edges e join
  nodes n on n.id = e.dst
  where e.src = ? and e.type in ('WORKED_AT', 'HAS_SKILL')
plan  SEARCH e USING INDEX e_out (src=? AND type=?)
      SEARCH n USING INTEGER PRIMARY KEY (rowid=?)
rows  9
first ('Skill', 'HAS_SKILL', '{"name": "Rust"}', None)
time  median 0.008 ms
      (7 runs, min 0.007, max 0.074)

```

### worked_at-rel (run-4)

```
$ python3 -I ask.py rel worked_at
select distinct x.person_id from positions x join companies
  c on c.id = x.company_id
  where c.name = ? order by 1
plan  SEARCH c USING COVERING INDEX
        sqlite_autoindex_companies_1 (name=?)
      SEARCH x USING INDEX pos_company (company_id=?)
      USE TEMP B-TREE FOR DISTINCT
rows  425
first (532,)
time  median 0.139 ms
      (7 runs, min 0.117, max 0.719)

```

### worked_at-doc (run-4)

```
$ python3 -I ask.py doc worked_at
select distinct p.id from profiles p, json_each(p.doc,
  '$.positions') e
  where e.value ->> 'company' = ? order by 1
plan  SCAN p
      SCAN e VIRTUAL TABLE INDEX 3:
rows  425
first (532,)
time  median 127.748 ms
      (7 runs, min 127.259, max 131.137)

```

### worked_at-graph (run-6)

```
$ python3 -I ask.py graph worked_at
select distinct e.src from nodes c join edges e on e.dst =
  c.id and e.type = 'WORKED_AT'
  where c.label = 'Company' and c.props ->> 'name' = ? order
  by 1
plan  SEARCH e USING COVERING INDEX e_out (ANY(src) AND
        type=?)
      BLOOM FILTER ON c (id=?)
      SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
rows  425
first (532,)
time  median 41.794 ms
      (7 runs, min 41.511, max 42.673)

```

### worked_at-graph-indexed (run-6)

```
$ python3 -I ask.py graph worked_at
select distinct e.src from nodes c join edges e on e.dst =
  c.id and e.type = 'WORKED_AT'
  where c.label = 'Company' and c.props ->> 'name' = ? order
  by 1
plan  SEARCH c USING INDEX n_name (label=? AND <expr>=?)
      SEARCH e USING COVERING INDEX e_in (dst=? AND type=?)
      USE TEMP B-TREE FOR DISTINCT
rows  425
first (532,)
time  median 0.074 ms
      (7 runs, min 0.072, max 0.136)

```

### near_rust-rel (run-6)

```
$ python3 -I ask.py rel near_rust
with recursive near(id, depth) as (select ?, 0
  union select c.b, n.depth + 1 from near n join connections
  c on c.a = n.id where n.depth < 3)
  select count(distinct n.id) from near n join person_skills
  ps on ps.person_id = n.id
  join skills s on s.id = ps.skill_id where s.name = 'Rust'
  and n.id <> 1
plan  CO-ROUTINE near
      SETUP
      SCAN CONSTANT ROW
      RECURSIVE STEP
      SCAN n
      SEARCH c USING PRIMARY KEY (a=?)
      USE TEMP B-TREE FOR count(DISTINCT)
      SEARCH s USING COVERING INDEX
        sqlite_autoindex_skills_1 (name=?)
      SCAN n
      SEARCH ps USING COVERING INDEX ps_skill (skill_id=?
        AND person_id=?)
rows  1
first (800,)
pass  0:1  1:15  2:293  3:5584
time  median 4.249 ms
      (7 runs, min 4.138, max 4.873)

```

### near_rust-doc (run-4)

```
$ python3 -I ask.py doc near_rust
with recursive near(id, depth) as (select ?, 0
  union select f.value, n.depth + 1 from near n join
  profiles p on p.id = n.id, json_each(p.doc,
  '$.connections') f
  where n.depth < 3)
  select count(distinct n.id) from near n join profiles p on
  p.id = n.id
  where exists (select 1 from json_each(p.doc, '$.skills') s
  where s.value = 'Rust') and n.id <> 1
plan  CO-ROUTINE near
      SETUP
      SCAN CONSTANT ROW
      RECURSIVE STEP
      SCAN n
      SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
      SCAN f VIRTUAL TABLE INDEX 3:
      USE TEMP B-TREE FOR count(DISTINCT)
      SCAN n
      SEARCH p USING INTEGER PRIMARY KEY (rowid=?)
      CORRELATED SCALAR SUBQUERY 3
      SCAN s VIRTUAL TABLE INDEX 3:
rows  1
first (800,)
pass  0:1  1:15  2:293  3:5584
time  median 12.161 ms
      (7 runs, min 12.065, max 13.343)

```

### near_rust-graph (run-4)

```
$ python3 -I ask.py graph near_rust
with recursive near(id, depth) as (select ?, 0
  union select e.dst, n.depth + 1 from near n join edges e
  on e.src = n.id and e.type = 'KNOWS' where n.depth < 3)
  select count(distinct n.id) from near n join edges h on
  h.src = n.id and h.type = 'HAS_SKILL'
  and h.dst = (select id from nodes where label = 'Skill'
  and props ->> 'name' = 'Rust') where n.id <> 1
plan  CO-ROUTINE near
      SETUP
      SCAN CONSTANT ROW
      RECURSIVE STEP
      SCAN n
      SEARCH e USING COVERING INDEX e_out (src=? AND type=?)
      USE TEMP B-TREE FOR count(DISTINCT)
      SCAN n
      SEARCH h USING COVERING INDEX e_in (dst=? AND type=?
        AND src=?)
      SCALAR SUBQUERY 3
      SEARCH nodes USING INDEX n_label (label=?)
rows  1
first (800,)
pass  0:1  1:15  2:293  3:5584
time  median 4.790 ms
      (7 runs, min 4.717, max 5.608)

```

### rename (run-6)

```
$ python3 -I ask.py all rename
rename 'Nimbus Analytics' -> 'Nimbus Analytics Inc'
relational: 1 row, 7.431 ms
graph:      1 row, 7.183 ms
document:   425 rows (200562 bytes of JSON), 147.289 ms

```

### index (run-4)

```
$ python3 -I ask.py graph index
create index n_name on nodes(label, props ->> 'name')
done in 295 ms

```

### build (run-4)

```
$ python3 -I models.py out 100000
SQLite 3.45.1, Python 3.12.3, Linux-6.6.87.1-microsoft-standard-WSL2-x86_64-with-glibc2.39
100000 people, 200 companies, 1999766 stored connection rows, 7 runs each

== profile / rel: median 0.009 ms (min 0.008, max 0.134), 1 rows
   plan: SEARCH p USING INTEGER PRIMARY KEY (rowid=?) | CORRELATED SCALAR SUBQUERY 1 | SEARCH x USING INDEX pos_person (person_id=?) | SEARCH c USING INTEGER PRIMARY KEY (rowid=?) | CORRELATED SCALAR SUBQUERY 2 | USE TEMP B-TREE FOR json_group_array(ORDER BY) | SEARCH ps USING PRIMARY KEY (person_id=?) | SEARCH s USING INTEGER PRIMARY KEY (rowid=?)
   first row: ('{"name":"Dana Example","headline":"Data Engineer","positions":[{"company":"Atlas Cloud","title":"Senior Engineer","start":2000,"end":2002},{"company":"Blue Software","title":"Software Engineer","start":2002,"end":2003},{"company":"Atlas Analytics","title":"Data Engineer","start":2003,"end":2004}],
== profile / doc: median 0.002 ms (min 0.001, max 0.033), 1 rows
   plan: SEARCH profiles USING INTEGER PRIMARY KEY (rowid=?)
   first row: ('{"name": "Dana Example", "headline": "Data Engineer", "positions": [{"company": "Atlas Cloud", "title": "Senior Engineer", "start": 2000, "end": 2002}, {"company": "Blue Software", "title": "Software Engineer", "start": 2002, "end": 2003}, {"company": "Atlas Analytics", "title": "Data Engineer", "
== profile / graph: median 0.010 ms (min 0.007, max 0.045), 9 rows
   plan: SEARCH e USING INDEX e_out (src=? AND type=?) | SEARCH n USING INTEGER PRIMARY KEY (rowid=?)
   first row: ('Skill', 'HAS_SKILL', '{"name": "Rust"}', None)

== worked_at / rel: median 0.121 ms (min 0.115, max 0.526), 425 rows
   plan: SEARCH c USING COVERING INDEX sqlite_autoindex_companies_1 (name=?) | SEARCH x USING INDEX pos_company (company_id=?) | USE TEMP B-TREE FOR DISTINCT
   first row: (532,)
== worked_at / doc: median 128.307 ms (min 126.739, max 131.379), 425 rows
   plan: SCAN p | SCAN e VIRTUAL TABLE INDEX 3:
   first row: (532,)
== worked_at / graph: median 42.219 ms (min 41.451, max 44.557), 425 rows
   plan: SEARCH e USING COVERING INDEX e_out (ANY(src) AND type=?) | BLOOM FILTER ON c (id=?) | SEARCH c USING INTEGER PRIMARY KEY (rowid=?)
   first row: (532,)
   same answer in all three: True

== near_rust / rel: median 4.440 ms (min 4.276, max 4.934), 1 rows
   plan: CO-ROUTINE near | SETUP | SCAN CONSTANT ROW | RECURSIVE STEP | SCAN n | SEARCH c USING PRIMARY KEY (a=?) | USE TEMP B-TREE FOR count(DISTINCT) | SEARCH s USING COVERING INDEX sqlite_autoindex_skills_1 (name=?) | SCAN n | SEARCH ps USING COVERING INDEX ps_skill (skill_id=? AND person_id=?)
   first row: (800,)
== near_rust / doc: median 13.179 ms (min 12.942, max 14.462), 1 rows
   plan: CO-ROUTINE near | SETUP | SCAN CONSTANT ROW | RECURSIVE STEP | SCAN n | SEARCH p USING INTEGER PRIMARY KEY (rowid=?) | SCAN f VIRTUAL TABLE INDEX 3: | USE TEMP B-TREE FOR count(DISTINCT) | SCAN n | SEARCH p USING INTEGER PRIMARY KEY (rowid=?) | CORRELATED SCALAR SUBQUERY 3 | SCAN s VIRTUAL TABLE INDEX 3:
   first row: (800,)
== near_rust / graph: median 5.050 ms (min 4.929, max 5.576), 1 rows
   plan: CO-ROUTINE near | SETUP | SCAN CONSTANT ROW | RECURSIVE STEP | SCAN n | SEARCH e USING COVERING INDEX e_out (src=? AND type=?) | USE TEMP B-TREE FOR count(DISTINCT) | SCAN n | SEARCH h USING COVERING INDEX e_in (dst=? AND type=? AND src=?) | SCALAR SUBQUERY 3 | SEARCH nodes USING INDEX n_label (label=?)
   first row: (800,)
   same answer in all three: True

== worked_at / graph after: create index n_name on nodes(label, props ->> 'name')
   median 0.080 ms (min 0.073, max 0.130), 425 rows, same answer: True
   plan: SEARCH c USING INDEX n_name (label=? AND <expr>=?) | SEARCH e USING COVERING INDEX e_in (dst=? AND type=?) | USE TEMP B-TREE FOR DISTINCT

== rename 'Nimbus Analytics' -> 'Nimbus Analytics Inc'
   relational: 1 row, 1.412 ms
   graph:      1 row, 2.273 ms
   document:   425 rows (200562 bytes of JSON rewritten), 152.010 ms

file sizes (MB): {"rel": 51.3, "doc": 52.5, "graph": 206.6}

```
