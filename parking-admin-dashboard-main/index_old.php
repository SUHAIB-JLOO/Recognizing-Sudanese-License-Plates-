<?php
require 'db.php';

$mongo = new MongoDBConnection();
$db = $mongo->getDb();

// Clear data if requested
if (isset($_POST['clear_data'])) {
    $db->cars->deleteMany([]);  // Clear all entries
    header("Location: index.php");  // Prevent form resubmission
    exit();
}

// Fetch all car records sorted by licensePlate and entryTime
$cars = $db->cars->find([], ['sort' => ['licensePlate' => 1, 'entryTime' => 1]]);

// Use DateTime to calculate the difference between entry and exit times
function calculate_duration($entryTime, $exitTime) {
    try {
        $entry = new DateTime($entryTime);
        $exit = new DateTime($exitTime);
        $interval = $entry->diff($exit);
        return $interval->i + ($interval->h * 60);  // Return duration in minutes
    } catch (Exception $e) {
        return "خطأ في التوقيت";
    }
}

?>

<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>لوحة تحكم مواقف السيارات</title>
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

<h1>لوحة تحكم مواقف السيارات</h1>

<table>
    <tr>
        <th>رقم اللوحة</th>
        <th>وقت الدخول</th>
        <th>وقت الخروج</th>
        <th>الحالة</th>
        <th>مدة الوقوف (دقائق)</th>
        <th>الدفع (بالريال اليمني)</th>
        <th>حالة الدفع</th>
    </tr>

    <?php
    $previous_parked = [];  // Store parked cars for matching with exits

    foreach ($cars as $car) {
        $licensePlate = $car['licensePlate'];
        $entryTime = $car['entryTime'];
        $status = $car['status'];

        // Initialize placeholders
        $exitTime = "غير محدد";
        $duration = "غير محدد";
        $payment = "غير محدد";
        $paymentStatus = "غير محدد";

        if ($status === 'parked') {
            // Store the parked car for later comparison
            $previous_parked[$licensePlate] = $entryTime;
        } elseif ($status === 'left' && isset($previous_parked[$licensePlate])) {
            // Match 'left' status with its previous 'parked' record
            $exitTime = $car['entryTime'];  // For left cars, we treat this as exitTime
            $entryTime = $previous_parked[$licensePlate];  // Get the entryTime from the parked record

            // Calculate duration and payment
            $duration = calculate_duration($entryTime, $exitTime);
            if (is_numeric($duration)) {
                if ($duration < 1) {
                    $payment = "مجانا";  // Free if less than a minute
                } else {
                    $payment = $duration * 100;  // Assume 100 Yemeni Riyals per minute
                }
                $paymentStatus = "مدفوع";  // Payment status
            }

            // Remove the car from the parked list (we've matched it with a left record)
            unset($previous_parked[$licensePlate]);

            // Output the 'left' status only (do not display the 'parked' entry twice)
            echo "<tr>
                    <td>$licensePlate</td>
                    <td>$entryTime</td>
                    <td>$exitTime</td>
                    <td>$status</td>
                    <td>$duration</td>
                    <td>$payment</td>
                    <td>$paymentStatus</td>
                  </tr>";
        }
    }

    // For cars still parked, we display their entry times with placeholders for the rest
    foreach ($previous_parked as $licensePlate => $entryTime) {
        echo "<tr>
                <td>$licensePlate</td>
                <td>$entryTime</td>
                <td>غير محدد</td>
                <td>parked</td>
                <td>غير محدد</td>
                <td>غير محدد</td>
                <td>غير محدد</td>
              </tr>";
    }
    ?>
</table>

<form method="post">
    <button class="btn" type="submit" name="clear_data">مسح البيانات</button>
</form>

</body>
</html>
