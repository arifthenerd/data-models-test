update profiles set doc = json_set(doc, '$.positions',
  (select json_group_array(
     case when e.value ->> 'company' = 'Nimbus Analytics'
     then json_set(e.value, '$.company', 'Nimbus Analytics Inc')
     else json(e.value) end order by e.key)
   from json_each(doc, '$.positions') e))
where exists (select 1 from json_each(doc, '$.positions') e
  where e.value ->> 'company' = 'Nimbus Analytics')
returning id, doc ->> '$.name';
