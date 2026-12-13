explain query plan
select distinct x.person_id from positions x
join companies c on c.id = x.company_id
where c.name = 'Nimbus Analytics';
