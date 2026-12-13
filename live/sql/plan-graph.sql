explain query plan
select distinct e.src from nodes c
join edges e on e.dst = c.id and e.type = 'WORKED_AT'
where c.label = 'Company'
  and c.props ->> 'name' = 'Nimbus Analytics';
