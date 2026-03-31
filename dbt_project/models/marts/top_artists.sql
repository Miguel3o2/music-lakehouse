with base as (
    select
        artist_name,
        play_count,
        listeners,
        rank,
        extracted_at,
        round(
            play_count::numeric / nullif(listeners, 0), 2
        ) as avg_plays_per_listener
    from {{ ref('stg_artists') }}
),
percentiles as (
    select
        percentile_cont(0.75) within group (order by listeners) as p75_listeners,
        percentile_cont(0.50) within group (order by listeners) as p50_listeners
    from base
)
select
    b.rank,
    b.artist_name,
    b.play_count,
    b.listeners,
    b.avg_plays_per_listener,
    case
        when b.listeners >= p.p75_listeners then 'mainstream'
        when b.listeners >= p.p50_listeners then 'popular'
        else 'rising'
    end as popularity_tier,
    b.extracted_at
from base b
cross join percentiles p
order by b.rank asc
