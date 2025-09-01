<?php

class ParkingService {

    public function calculateDuration($entryTime, $exitTime) {
        if ($exitTime === 'Undefined') {
            return "Undefined";
        }

        try {
            $entry   = new DateTime($entryTime);
            $exit    = new DateTime($exitTime);
            $interval = $entry->diff($exit);
            return $interval->h * 60 + $interval->i;  // Duration in minutes
        } catch (Exception $e) {
            return "Timestamp Error";
        }
    }

    public function calculatePayment($duration) {
        // preserve existing behavior for errors
        if ($duration === 'Undefined' || $duration === 'Timestamp Error') {
            return "Undefined";
        }

        // 1. Free for first 10 minutes
        if ($duration <= 10) {
            return "Free";
        }

        $totalFee = 0;

        // 2. Handle full 24h blocks
        $fullDays = intdiv($duration, 1440);
        $totalFee += $fullDays * 1000;

        // 3. Handle remainder after full days
        $remaining = $duration % 1440;
        if ($remaining > 10) {
            // subtract the free 10 minutes
            $billable = $remaining - 10;
            // any fraction of an hour counts as a full hour
            $hours = (int) ceil($billable / 60);

            if ($hours <= 6) {
                // £50 per hour for up to 6 hours
                $partial = $hours * 50;
            } else {
                // £50 × 6 hours + £80 for each hour beyond 6
                $partial = 6 * 50 + ($hours - 6) * 80;
            }

            // cap at £1,000 for this partial day
            $partial = min($partial, 1000);
            $totalFee += $partial;
        }

        return $totalFee;
    }
}
