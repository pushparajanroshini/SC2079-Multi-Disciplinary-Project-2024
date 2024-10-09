from bluetoothapi import BluetoothAPI
from algorpi import AlgoAPI
import time

# Initialize the BluetoothAPI and AlgoAPI objects
bt_api = BluetoothAPI()
algo_api = AlgoAPI()

def main():
    # Connect to Bluetooth
    print("[Main] Connecting to Android via Bluetooth...")
    bt_api.connect()

    # Connect to AlgoAPI (which is the Flask server on RPi listening for path data)
    print("[Main] Starting AlgoAPI Flask server...")
    algo_api.start_server()

    # URL of the PC server for sending obstacle data
    pc_url = 'http://192.168.37.24:5000/obstacle_data'  # Adjust the IP address of the PC

    while True:
        # Wait for a message from the Android tablet
        message = bt_api.read()
        
        if message:
            decoded_message = message.decode('utf-8').strip()

            # Print the received message
            print("[Main] Received message from Android:", decoded_message)

            # Parse the message with the new format ALG:x,y,face,id;...
            if decoded_message.startswith("ALG:"):
                print("[Main] Parsing obstacle data from Android...")
                obstacle_data = parse_obstacle_message(decoded_message)
                algo_api.send_obstacle_data(pc_url, obstacle_data)

            # Optionally send an acknowledgment back to the tablet
            bt_api.write(f"Received and processed: {decoded_message}".encode())

        # Check for disconnections and reconnect if necessary
        if bt_api.check_connection():
            print("[Main] Bluetooth connection lost. Trying to reconnect...")
            bt_api.connect()

        # Add a slight delay to prevent the loop from running too fast
        time.sleep(1)

def parse_obstacle_message(message):
    """
    Function to parse the obstacle data message received from Android in the format:
    "ALG:x,y,face,id;..."
    
    Returns a JSON-compatible dictionary with obstacles formatted as:
    {"obstacles": [[x1, y1, "face1"], [x2, y2, "face2"], ...]}
    """
    obstacles = []
    
    # Remove the "ALG:" prefix and split the data by semicolon
    message = message.replace("ALG:", "")
    obstacle_entries = message.split(";")

    for entry in obstacle_entries:
        # Split each obstacle entry by comma to extract x, y, face, and id
        coords = entry.split(",")
        if len(coords) == 4:
            x_coord = int(coords[0])
            y_coord = int(coords[1])
            face_direction = coords[2]
            # obstacle_id = int(coords[3])
            # Append to obstacles as [x_coord, y_coord, face_direction]
            obstacles.append([x_coord, y_coord, face_direction])

    # Return the formatted dictionary
    return {"obstacles": obstacles}

if __name__ == "__main__":
    main()
