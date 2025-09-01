import requests
import json


class APIClient:
    def __init__(self, base_url):
        self.base_url = base_url

    def send_vehicle_data(self, plate_number, entry_time, status):
        # Prepare the URL and data payload
        url = f"{self.base_url}/api.php"
        data = {
            "licensePlate": plate_number,
            "entryTime": entry_time,
            "status": status  # Include status as "parked" or "left"
        }
        print(f"Sending request to: {url} with data: {data}")

        # Make a POST request to the API
        response = requests.post(url, json=data)

        # Log the response
        print(f"Response Status Code: {response.status_code}")
        print(f"Response Text: {response.text}")

        # Check the response status and return JSON response
        if response.status_code == 200:
            return response.json()
        else:
            raise Exception(f"Request failed: {response.text}")
