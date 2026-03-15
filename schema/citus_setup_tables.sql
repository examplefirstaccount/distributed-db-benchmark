SELECT * from master_add_node('citus_worker_1', 5432);
SELECT * from master_add_node('citus_worker_2', 5432);

-- DROP TABLE IF EXISTS checkins, friendships, users, pois CASCADE;
-- SELECT run_command_on_workers('DROP TABLE IF EXISTS checkins, friendships, users, pois CASCADE');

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
    id BIGSERIAL,
    user_id VARCHAR(50),
    venue_id VARCHAR(50),
    utc_time TIMESTAMP,
    timezone_offset_mins INT
);

CREATE TABLE IF NOT EXISTS friendships (
    user_id VARCHAR(50),
    friend_id VARCHAR(50),
    snapshot_type VARCHAR(10),
    PRIMARY KEY (user_id, friend_id, snapshot_type)
);

SELECT create_distributed_table('users', 'user_id');
SELECT create_distributed_table('checkins', 'user_id');
SELECT create_distributed_table('friendships', 'user_id');
SELECT create_reference_table('pois');

ALTER TABLE checkins ADD CONSTRAINT fk_user FOREIGN KEY (user_id) REFERENCES users(user_id);
ALTER TABLE checkins ADD CONSTRAINT fk_venue FOREIGN KEY (venue_id) REFERENCES pois(venue_id);

-- DROP INDEX IF EXISTS idx_pois_country;
-- DROP INDEX IF EXISTS idx_pois_category;
-- DROP INDEX IF EXISTS idx_checkins_venue;

CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pois_country ON pois(country);
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_pois_category
  ON pois USING gin(to_tsvector('english', category));
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_checkins_venue ON checkins(venue_id);
