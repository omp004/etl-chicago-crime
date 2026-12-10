-- Three layers, a common pattern on data teams:
--   raw       -> exactly what the source gave us (all TEXT)
--   staging   -> typed and deduplicated
--   analytics -> cleaned + engineered features, ready for modeling and dashboards
CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS analytics;