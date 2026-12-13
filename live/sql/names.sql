select p.id, p.name from people p
where p.id in (
  select x.person_id from positions x
  join companies c on c.id = x.company_id
  where c.name = 'Nimbus Analytics')
order by p.id;
