<?php
require 'db.php';

// CORS headers for cross-origin access
header("Access-Control-Allow-Origin: *"); // Allow requests from any origin
header("Access-Control-Allow-Methods: POST, GET, OPTIONS"); // Allow these HTTP methods
header("Access-Control-Allow-Headers: Content-Type"); // Allow these headers

// Handle OPTIONS request (CORS preflight)
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit();
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    $mongo = new MongoDBConnection();
    $db = $mongo->getDb();

    // Get the data from the request body
    $data = json_decode(file_get_contents('php://input'), true);

    if ($data && isset($data['licensePlate'], $data['entryTime'], $data['status'])) {
        // Insert the car data into the MongoDB collection
        $db->cars->insertOne([
            'licensePlate' => $data['licensePlate'],
            'entryTime' => $data['entryTime'],
            'status' => $data['status'] // Example: parked
        ]);

        // Return success response
        echo json_encode(["status" => "success"]);
    } else {
        // Return error response if data is invalid
        echo json_encode(["status" => "error", "message" => "Invalid data"]);
    }
} else {
    // Return error response for unsupported HTTP methods
    echo json_encode(["status" => "error", "message" => "Invalid request method"]);
}
?>
