import requests
from flask import Flask, request, jsonify

# pending the pathfind func 

app = Flask(__name__)

@app.route('/obstacle_data', methods=['POST'])
def receive_obstacle_data():
    """
    Receives obstacle data from the RPi, runs a pathfinding algorithm, 
    and sends the generated path back to the RPi.
    """
    obstacle_data = request.get_json()
    
    print("Received obstacle data:", obstacle_data)
    
    # Run the pathfinding algorithm based on received obstacle data
    path = run_pathfinding(obstacle_data)
    
    # Send the path back to the RPi
    send_path_to_rpi(path)
    
    return jsonify({'status': 'Pathfinding complete and sent to RPi'})

def run_pathfinding(obstacles):
    """
    Placeholder for a pathfinding algorithm that generates a path 
    based on the received obstacles.
    """
    
    # For now, return a simple mock path
    return [{'x': 1, 'y': 1}, {'x': 2, 'y': 2}]  # Replace with real pathfinding logic

def send_path_to_rpi(path):
    """
    Sends the generated path to the RPi.
    """
    rpi_url = 'http://192.168.37.37:5000/receive_path'  # Replace with RPi's actual IP
    try:
        response = requests.post(rpi_url, json={'path': path})
        print(response.data)
        if response.status_code == 200:
            print("Path sent successfully")
        else:
            print("Failed to send path: {response.status_code} {response.text}")
    except Exception as e:
        print("Error sending path to RPi: {e}")

if __name__ == '__main__':
    # Start the PC Flask server to receive obstacle data
    app.run(host='0.0.0.0', port=5000)
