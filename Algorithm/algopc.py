import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/obstacle_data', methods=['POST'])
def receive_obstacle_data():
    obstacle_data = request.get_json()
    print("Received obstacle data:", obstacle_data)
    # Run pathfinding algorithm based on obstacle data
    path = run_pathfinding(obstacle_data)
    return jsonify({'path': path})

def run_pathfinding(obstacles):
    # Placeholder for your pathfinding logic
    return [{'x': 1, 'y': 1}, {'x': 2, 'y': 2}]  # Example path


def send_path_to_rpi(path):
    rpi_url = 'http://192.168.37.29:5000/receive_path'
    response = requests.post(rpi_url, json={'path': path})
    if response.status_code == 200:
        print("Path sent successfully")


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)


