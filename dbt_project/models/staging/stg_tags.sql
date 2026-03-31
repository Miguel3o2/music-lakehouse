select
    tag_name,
    reach,
    taggings,
    rank,
    extracted_at::timestamp as extracted_at
from silver.tags
