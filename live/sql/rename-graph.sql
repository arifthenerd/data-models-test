update nodes
set props = json_set(props, '$.name', 'Nimbus Analytics Inc')
where label = 'Company'
  and props ->> 'name' = 'Nimbus Analytics'
returning id, props;
