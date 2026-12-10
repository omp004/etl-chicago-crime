-- STAGING: pick the columns we need from raw.crimes, give them real types,
-- and remove duplicate incidents.

DROP TABLE IF EXISTS staging.crimes;

CREATE TABLE staging.crimes AS
SELECT DISTINCT ON (id::bigint)              -- keep one row per incident id
    id::bigint                               AS id,
    case_number,
    date::timestamp                          AS occurred_at,
    block,
    iucr,
    primary_type,
    description,
    location_description,
    arrest::boolean                          AS arrest,
    domestic::boolean                        AS domestic,
    NULLIF(beat, '')::int                    AS beat,
    NULLIF(district, '')::int                AS district,
    NULLIF(ward, '')::int                    AS ward,
    NULLIF(community_area, '')::int          AS community_area,
    fbi_code,
    NULLIF(latitude, '')::double precision   AS latitude,
    NULLIF(longitude, '')::double precision  AS longitude,
    updated_on::timestamp                    AS updated_on
FROM raw.crimes
-- if an id appears more than once, keep its most recently updated version
ORDER BY id::bigint, updated_on::timestamp DESC;

ALTER TABLE staging.crimes ADD PRIMARY KEY (id);