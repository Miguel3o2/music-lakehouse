select
    track_name,
    artist_name,
    play_count,
    listeners,
    rank,
    extracted_at::timestamp as extracted_at
from silver.tracks
