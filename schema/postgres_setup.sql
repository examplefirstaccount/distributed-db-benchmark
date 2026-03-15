CREATE DATABASE foursquaredb;

\c foursquaredb;

-- DROP TABLE IF EXISTS checkins, friendships, users, pois CASCADE;

CREATE TABLE IF NOT EXISTS users (
    user_id VARCHAR(50) PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS pois (
    venue_id VARCHAR(50) PRIMARY KEY,
    latitude FLOAT,
    longitude FLOAT,
    category VARCHAR(255),
    country VARCHAR(5)
);

CREATE TABLE IF NOT EXISTS checkins (
    id BIGSERIAL PRIMARY KEY,
    user_id VARCHAR(50) REFERENCES users(user_id),
    venue_id VARCHAR(50) REFERENCES pois(venue_id),
    utc_time TIMESTAMP,
    timezone_offset_mins INT
);

CREATE TABLE IF NOT EXISTS friendships (
    user_id VARCHAR(50),
    friend_id VARCHAR(50),
    snapshot_type VARCHAR(10),
    PRIMARY KEY (user_id, friend_id, snapshot_type)
);

-- DROP INDEX IF EXISTS idx_pois_country;
-- DROP INDEX IF EXISTS idx_pois_category;
-- DROP INDEX IF EXISTS idx_checkins_venue;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pois_country ON pois(country);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pois_category
  ON pois USING gin(to_tsvector('english', category));
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_checkins_venue ON checkins(venue_id);
