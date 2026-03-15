CREATE KEYSPACE IF NOT EXISTS foursquaredb
WITH replication = {'class': 'SimpleStrategy', 'replication_factor': 3};

USE foursquaredb;

CREATE TABLE IF NOT EXISTS checkins_by_country (
    country text PRIMARY KEY,
    total_checkins counter
);

CREATE TABLE IF NOT EXISTS stable_friends_by_user (
    user_id text,
    friend_id text,
    PRIMARY KEY (user_id, friend_id)
);

CREATE TABLE IF NOT EXISTS checkins_by_user (
    user_id text,
    utc_time text,
    venue_id text,
    PRIMARY KEY (user_id, utc_time, venue_id)
) WITH CLUSTERING ORDER BY (utc_time DESC);

CREATE TABLE IF NOT EXISTS checkin_counts_by_venue (
    venue_id text PRIMARY KEY,
    total_checkins counter
);

CREATE TABLE IF NOT EXISTS pois (
    venue_id text PRIMARY KEY,
    latitude text,
    longitude text,
    country text,
    category_raw text,
    category_tokens set<text>
);

CREATE INDEX IF NOT EXISTS poi_category_tokens_idx ON pois (values(category_tokens));
