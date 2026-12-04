select *
from {{ ref('stg_x') }} as s
left join {{ ref('dim_y') }} as y on s.y_id = y.y_id
left join {{ ref('stg_x') }} as again on again.x_id = s.x_id
left join {{ ref('seed_z') }} as z on z.z_id = s.x_id
