import requests
from flask import Flask, jsonify, request

# Example obstacle data
obstacles = {'obstacle_1': [2, 3], 'obstacle_2': [5, 6]}
response = requests.post('http://192.168.37.24:5000/obstacle_data', json=obstacles)

if response.status_code == 200:
    print("Obstacle data sent successfully")

app = Flask(__name__)

@app.route('/receive_path', methods=['POST'])
# def receive_path():
#     path_data = request.get_json()
#     print("Received path data:", path_data)
#     # Execute movement instructions based on received path
#     execute_movement(path_data['path'])
#     return jsonify({'status': 'Path received and executed'})
# 
# def execute_movement(path):
#     # Code to move RPi according to the path
#     for waypoint in path:
#         print(f"Moving to {waypoint}")
#         # Add your movement code here

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
