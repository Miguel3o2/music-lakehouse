with base as (
    select
        tag_name,
        reach,
        taggings,
        rank,
        extracted_at,
        round(
            taggings::numeric / nullif(reach, 0), 2
        ) as taggings_per_listener
    from {{ ref('stg_tags') }}
)
select
    rank,
    tag_name,
    reach,
    taggings,
    taggings_per_listener,
    case
        when reach >= 100000 then 'mega genre'
        when reach >= 10000  then 'major genre'
        when reach >= 1000   then 'niche genre'
        else 'micro genre'
    end as genre_tier,
    extracted_at
from base
order by rank asc
