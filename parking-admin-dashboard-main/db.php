<?php

require 'vendor/autoload.php'; // load the Composer packages

class MongoDBConnection {
    private $client;
    private $db;

    public function __construct() {
        $this->client = new MongoDB\Client("mongodb://localhost:27017");
        $this->db = $this->client->selectDatabase('parking_system'); //  DB name
    }

    public function getDb() {
        return $this->db;
    }
}

?>
