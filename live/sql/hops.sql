with recursive near(id, depth) as (
  select 1, 0
  union
  select c.b, n.depth + 1 from near n
  join connections c on c.a = n.id
  where n.depth < 3)
select hop, count(*) as people from (
  select id, min(depth) as hop from near group by id)
group by hop;
