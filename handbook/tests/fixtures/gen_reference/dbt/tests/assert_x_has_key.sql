select * from {{ ref('fct_x') }} where x_id is null
