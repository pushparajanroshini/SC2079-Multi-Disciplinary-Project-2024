import requests
from flask import Flask, jsonify, request
import threading

class AlgoAPI:
    def __init__(self):
        # Flask app for receiving path data from the PC
        self.app = Flask(__name__)

        @self.app.route('/receive_path', methods=['POST'])
        
        def receive_path():
            path_data = request.get_json()
            print("Received path data:", path_data)
            # Execute movement instructions based on received path
            self.execute_movement(path_data['path'])
            return jsonify({'status': 'Path received and executed'})

    def start_server(self):
        # Start the Flask server in a separate thread to avoid blocking
        threading.Thread(target=self.app.run, kwargs={'host': '0.0.0.0', 'port': 5000}).start()

    def send_obstacle_data(self, pc_url, obstacles):
        """
        Sends obstacle data to the PC for pathfinding.

        obstacles should be in the format:
        {"obstacles": [[x1, y1, "face1"], [x2, y2, "face2"], ...]}
        """
        try:
            print(f"Sending obstacle data to {pc_url}: {obstacles}")
            response = requests.post(pc_url, json=obstacles)
            if response.status_code == 200:
                print("Obstacle data sent successfully")
            else:
                print(f"Failed to send obstacle data. Status code: {response.status_code}")
        except Exception as e:
            print(f"Error sending obstacle data: {e}")

    def execute_movement(self, path):
        """
        Code to move RPi according to the path
        """
        for waypoint in path:
            print(f"Moving to {waypoint}")
            # Add your movement code here
