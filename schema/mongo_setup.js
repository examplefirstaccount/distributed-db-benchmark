rs.initiate({
  _id: "myReplicaSet",
  members: [
    { _id: 0, host: "mongo_node_1:27017" },
    { _id: 1, host: "mongo_node_2:27017" },
    { _id: 2, host: "mongo_node_3:27017" }
  ]
});

while (!rs.isMaster().ismaster) {
    sleep(1000);
}

const db = db.getSiblingDB("foursquaredb");

db.createCollection("users");
db.createCollection("pois");
db.createCollection("checkins");

db.checkins.createIndex({ user_id: 1 });
db.checkins.createIndex({ venue_id: 1 });
db.checkins.createIndex({ country: 1 });
db.pois.createIndex({ location: "2dsphere" });
db.pois.createIndex({ category: "text" });
db.users.createIndex({ friends_before: 1 });
db.users.createIndex({ friends_after: 1 });
