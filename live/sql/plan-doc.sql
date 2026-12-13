explain query plan
select distinct p.id
from profiles p, json_each(p.doc, '$.positions') e
where e.value ->> 'company' = 'Nimbus Analytics';
