-- Gold: Top tracks ranked by play count with listener engagement ratio
with base as (
    select
        track_name,
        artist_name,
        play_count,
        listeners,
        rank,
        extracted_at,
        round(
            play_count::numeric / nullif(listeners, 0), 2
        ) as plays_per_listener
    from {{ ref('stg_tracks') }}
)
select
    rank,
    track_name,
    artist_name,
    play_count,
    listeners,
    plays_per_listener,
    case
        when plays_per_listener >= 10 then 'highly replayed'
        when plays_per_listener >= 5  then 'moderate replays'
        else 'casual listen'
    end as replay_category,
    extracted_at
from base
order by rank asc