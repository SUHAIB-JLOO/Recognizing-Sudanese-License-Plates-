<?php

require 'db.php';
require 'CarRepository.php';
require 'ParkingService.php';

// Initialize the repository and services
$mongo = new MongoDBConnection();
$db = $mongo->getDb();
$carRepository = new CarRepository($db);
$parkingService = new ParkingService();

// Clear data if requested
if (isset($_POST['clear_data'])) {
    $carRepository->clearAllCars();
    header("Location: index.php");
    exit();
}

$cars = $carRepository->getAllCars();
$previous_parked = [];  // Store parked cars for matching with exits

?>

<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Parking Management Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background-color: #f4f4f4;
            text-align: center;
        }
        table {
            margin: 20px auto;
            border-collapse: collapse;
            width: 80%;
        }
        table, th, td {
            border: 1px solid #ccc;
        }
        th, td {
            padding: 10px;
            text-align: center;
        }
        th {
            background-color: #4CAF50;
            color: white;
        }
        .btn {
            margin: 20px;
            padding: 10px 20px;
            background-color: #4CAF50;
            color: white;
            border: none;
            cursor: pointer;
        }
        .btn:hover {
            background-color: #45a049;
        }
    </style>
</head>
<body>

<h1>Parking Management Dashboard</h1>

<table>
    <tr>
       <th>Payment (Sudanese Pound)</th>
        <th>Payment Status</th>
        <th>Status</th>
        <th>Parking Duration (minutes)</th>
        <th>Exit Time</th>
        <th>Entry Time</th>
        <th>License Plate Number</th>
    </tr>

    <?php
    foreach ($cars as $car) {
        $payment = "undefined";
        $paymentStatus = "undefined";
        $duration = "undefined";
        $exitTime = "undefined";
        $status = $car['status'];
        $entryTime = $car['entryTime'];
        $licensePlate = $car['licensePlate'];

        if ($status === 'parked') {
            $previous_parked[$licensePlate] = $entryTime;
        } elseif ($status === 'left' && isset($previous_parked[$licensePlate])) {
            $exitTime = $car['entryTime'];
            $entryTime = $previous_parked[$licensePlate];

            $duration = $parkingService->calculateDuration($entryTime, $exitTime);
            if (is_numeric($duration)) {
                $payment = $parkingService->calculatePayment($duration);
                $paymentStatus = "paid";
            }

            unset($previous_parked[$licensePlate]);

            echo "<tr>
                    <td>$payment</td>
                    <td>$paymentStatus</td>
                    <td>$status</td>
                    <td>$duration</td>
                    <td>$exitTime</td>
                    <td>$entryTime</td>
                    <td>$licensePlate</td>
                  </tr>";
        }
    }

    foreach ($previous_parked as $licensePlate => $entryTime) {
        echo "<tr>
                <td>undefined</td>
                <td>undefined</td>
                <td>undefined</td>
                <td>parked</td>
                <td>undefined</td>
                <td>$entryTime</td>
                <td>$licensePlate</td>
              </tr>";
    }
    ?>
</table>

<form method="post">
    <button class="btn" type="submit" name="clear_data">clear_data</button>
</form>

</body>
</html>
