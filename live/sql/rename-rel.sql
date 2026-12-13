update companies set name = 'Nimbus Analytics Inc'
where name = 'Nimbus Analytics'
returning id, name;
