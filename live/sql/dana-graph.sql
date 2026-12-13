select e.type, n.label, n.props ->> 'name' as name
from edges e join nodes n on n.id = e.dst
where e.src = 1;
