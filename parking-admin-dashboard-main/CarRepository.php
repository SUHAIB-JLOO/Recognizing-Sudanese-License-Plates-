<?php

class CarRepository {
    private $db;

    public function __construct($db) {
        $this->db = $db;
    }

    public function getAllCars() {
        return $this->db->cars->find([], ['sort' => ['licensePlate' => 1, 'entryTime' => 1]]);
    }

    public function clearAllCars() {
        $this->db->cars->deleteMany([]);
    }

    public function addCar($carData) {
        $this->db->cars->insertOne($carData);
    }
}
