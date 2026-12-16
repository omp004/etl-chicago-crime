-- FEATURES: build analytics.crimes_features from staging.crimes.
-- Every choice here comes from the EDA in notebooks/eda.ipynb.

DROP TABLE IF EXISTS analytics.crimes_features;

CREATE TABLE analytics.crimes_features AS
WITH base AS (
    SELECT
        *,
        EXTRACT(HOUR FROM occurred_at)::int    AS hour,
        EXTRACT(ISODOW FROM occurred_at)::int  AS day_of_week,  -- 1 = Mon ... 7 = Sun
        EXTRACT(MONTH FROM occurred_at)::int   AS month,
        -- EDA: exactly 00:00 and 12:00 are default times used when the real time is unknown
        (occurred_at::time IN ('00:00:00', '12:00:00'))::int AS default_time,
        COUNT(*) OVER (PARTITION BY primary_type)          AS type_count
    FROM staging.crimes
    -- EDA: only 10 rows lack ward/community area, so drop them
    WHERE ward IS NOT NULL
      AND community_area BETWEEN 1 AND 77 -- also excludes NULL and placeholder values like 0
)
SELECT
    id,
    occurred_at,
    primary_type,

    -- EDA: types with fewer than 100 incidents are too rare to learn from
    CASE WHEN type_count < 100 THEN 'OTHER' ELSE primary_type END AS crime_type,

    -- EDA: arrest rates split into police-initiated (~80-98%) vs victim-reported (~3-10%)
    (primary_type IN (
        'NARCOTICS', 'OTHER NARCOTIC VIOLATION', 'WEAPONS VIOLATION',
        'CONCEALED CARRY LICENSE VIOLATION', 'LIQUOR LAW VIOLATION',
        'PROSTITUTION', 'INTERFERENCE WITH PUBLIC OFFICER', 'GAMBLING'
    ))::int AS police_initiated,

    -- EDA: 0.5% missing; keep the rows and label them
    COALESCE(location_description, 'UNKNOWN') AS location_description,

    -- EDA: 130 values collapsed into 8 groups. ORDER MATTERS: the first matching rule wins.
    CASE
        WHEN location_description IS NULL THEN 'UNKNOWN'
        WHEN location_description LIKE 'CTA%'
          OR location_description LIKE 'AIRPORT%'
          OR location_description LIKE '%TRAIN%'
          OR location_description LIKE '%PLATFORM%'
          OR location_description IN ('TAXICAB', 'OTHER COMMERCIAL TRANSPORTATION')
            THEN 'TRANSIT'
        WHEN location_description LIKE 'RESIDEN%'       -- before parking: catches RESIDENCE - GARAGE
          OR location_description LIKE '%APARTMENT%'
          OR location_description = 'DRIVEWAY - RESIDENTIAL'
        OR location_description LIKE 'CHA %'           -- Chicago Housing Authority property
          OR location_description = 'NURSING / RETIREMENT HOME'
            THEN 'RESIDENCE'
        WHEN location_description LIKE 'PARKING%'
          OR location_description LIKE 'VEHICLE%'       -- before commercial: catches VEHICLE NON-COMMERCIAL
            THEN 'VEHICLE / PARKING'
        WHEN location_description IN ('STREET', 'SIDEWALK', 'ALLEY', 'PARK PROPERTY',
                                      'HIGHWAY / EXPRESSWAY', 'VACANT LOT / LAND', 'BRIDGE')
          OR location_description LIKE 'LAKEFRONT%'
            THEN 'STREET / OUTDOOR'
        WHEN location_description LIKE 'SCHOOL%'
          OR location_description LIKE '%HOSPITAL%'
          OR location_description LIKE '%COLLEGE%'
          OR location_description LIKE '%GOVERNMENT%'
          OR location_description LIKE '%CHURCH%'
          OR location_description LIKE '%POLICE%'
          OR location_description LIKE '%LIBRARY%'
          OR location_description LIKE '%DAY CARE%'
          OR location_description LIKE '%MEDICAL%'
            THEN 'INSTITUTIONAL'
        WHEN location_description LIKE '%STORE%'
          OR location_description LIKE '%RESTAURANT%'
          OR location_description LIKE '%COMMERCIAL%'
          OR location_description LIKE '%BUSINESS%'
          OR location_description LIKE '%TAVERN%'
          OR location_description LIKE '%BANK%'
          OR location_description LIKE 'HOTEL%'
          OR location_description = 'GAS STATION'
          OR location_description LIKE '%DEALERSHIP%'
          OR location_description LIKE 'FACTORY%'
          OR location_description IN ('ATHLETIC CLUB', 'CURRENCY EXCHANGE', 'SPORTS ARENA / STADIUM',
                                      'BARBERSHOP', 'CAR WASH', 'WAREHOUSE')
            THEN 'COMMERCIAL'
        ELSE 'OTHER'
    END AS location_group,

    district,
    ward,
    community_area,
    latitude,     -- EDA: 1.2% missing; kept as NULL, only used for maps
    longitude,

    hour,
    day_of_week,
    month,
    (day_of_week IN (6, 7))::int AS is_weekend,
    CASE
        WHEN month IN (12, 1, 2) THEN 'WINTER'
        WHEN month IN (3, 4, 5)  THEN 'SPRING'
        WHEN month IN (6, 7, 8)  THEN 'SUMMER'
        ELSE 'FALL'
    END AS season,
    default_time,

    -- Built from TWO columns (day + hour): Fri/Sat 8pm-midnight or Sat/Sun midnight-4am.
    -- Skipped for default-time records, since their hour isn't real.
    CASE
        WHEN default_time = 0
         AND ((day_of_week IN (5, 6) AND hour >= 20)
           OR (day_of_week IN (6, 7) AND hour < 4))
        THEN 1 ELSE 0
    END AS is_weekend_night,

    domestic::int AS domestic,
    arrest::int   AS arrested       -- the target the model will predict
FROM base;

ALTER TABLE analytics.crimes_features ADD PRIMARY KEY (id);