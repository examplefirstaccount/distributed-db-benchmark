SELECT * from master_add_node('citus_worker_1', 5432);
SELECT * from master_add_node('citus_worker_2', 5432);

CREATE DATABASE foursquaredb;
SELECT run_command_on_workers('CREATE DATABASE foursquaredb');
