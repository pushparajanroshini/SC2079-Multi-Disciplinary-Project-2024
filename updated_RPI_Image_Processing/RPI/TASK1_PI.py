import socket
import time
from threading import Lock, Thread
import requests
from bluetoothapi import BluetoothAPI
from flask import Flask, jsonify, request
from serialapi import SerialAPI

#edit 
from editedstreamserver14oct import StreamServer
from TCPrpiPC import PC

# Initialize the BluetoothAPI and AlgoAPI objects
bt_api = BluetoothAPI()
stm_api = SerialAPI()
pc = PC()

app = Flask(__name__)
global_stm_path=None
global_obstacle_id=None
global_lock = Lock()
process_pc_receive = None
process_pc_stream = None
   
@app.route('/receive_path', methods=['POST'])
def receive_path():
    global global_stm_path
    global global_obstacle_id
    path_data=request.get_json()
    print("Received obstacle data request")   
    if path_data and "path" in path_data:
        print("[Flask Server] Received path data", path_data["path"])
        stm_path = parse_path_message(path_data["path"])
        print(stm_path)
        with global_lock:
            global_obstacle_id = path_data["visits"]
            global_stm_path = stm_path
            return jsonify({"message":"Path data recieved and executed."}),200
    return jsonify({"message":"No valid data received."}),400

def initialize(pc):
    try:
        # let stream server start before calling other sockets.
        process_pc_stream = Thread(target=stream_start)
        print("Stream started")
        process_pc_stream.start()  # Start the Stream
        time.sleep(0.1)
        
        pc.connect()
        if pc.connected:
            print("PC successfully connected.")
        else:
            print("Failed to connect to PC")

        process_pc_receive = Thread(target=pc_receive, args=(pc, bt_api))
        process_pc_receive.start()
        
    except OSError as e:
        print("Initialisation failed: ", e)
        
def pc_receive(pc, bt_api) -> None:
    last_image = None
    
    def set_last_image(img) -> None:
        nonlocal last_image
        print(f"Setting last_image as {img}")
        last_image = img
        
    while True:
        try:
            message_rcv = pc.receive()
            if not message_rcv:  # None or empty msg
                print("No msg received, breaking loop.")
                break
            
            print(f"Received from PC: {message_rcv}")
            
            if "NONE" in message_rcv:
                set_last_image("NONE")
            else:
                msg_split = message_rcv.split(",")
                if len(msg_split) != 3:
                    continue
                
                print(f"Split message: {msg_split}")
                
                obstacle_ids = msg_split[0]
                if not obstacle_ids:
                    print("No valid obstacle IDs found.")
                    continue
                
                confidence_level_str = msg_split[1]
                object_id = msg_split[2]

                try:
                    confidence_level = float(confidence_level_str)
                except ValueError:
                    confidence_level = None

                print(f"Obstacle IDs: {obstacle_ids}")
                print(f"Confidence level: {confidence_level}")
                print(f"Object ID: {object_id}")

                if object_id is "NONE":
                    object_id = 50
                    confidence_level = 0

                if confidence_level is not None and obstacle_ids:
                    # Pair the last obstacle ID with the image ID
                
                    last_obstacle_id = obstacle_ids  # Last valid obstacle ID
                    print(f"Sending over Bluetooth: TARGET,{last_obstacle_id},{object_id} with confidence level {confidence_level}")
                    try:
                        bt_api.write(f"TARGET,{last_obstacle_id},{object_id}")
                    except Exception as e:
                        print(f"Bluetooth send failed: {e}")

        except OSError as e:
            print(f"Error in receiving data: {e}")
            time.sleep(1)
            break

        except socket.timeout:
            print("Socket timed out, retrying...")
            continue

def stream_start():
    try: 
        StreamServer().start(framerate=15, quality=45)
    except Exception as e:
        print(f"Error starting stream:{e}")

def detect_obstacle(flask_server_url:str, obstacle_id: str) -> None:
    """
    Sends an obstacle detection request to the Flask server on the PC.
    """
    try:
        payload = {
            "task": "DETECT",
            "obstacle_id": obstacle_id
        }
        response = requests.post(flask_server_url, json=payload)
        if response.status_code == 200:
            print(f"Detection command successfully sent for obstacle_id: {obstacle_id}")
        else:
            print(f"Failed to send detect command: {response.text}")
    except Exception as e:
        print(f"Error sending detect command to Flask server: {e}")

def request_stitching(flask_server_url:str, segment_count : int) -> None:
    """
    Sends a request to the Flask server to perform ing.
    """
    try:
        payload = {
            "task": "PERFORM STITCHING",
            "stitch_len":segment_count
        }
        response = requests.post(flask_server_url, json=payload)
        if response.status_code == 200:
            print(f"Stitching command successfully sent with {segment_count} segments.")
        else:
            print(f"Failed to send stitching command: {response.text}")
    except Exception as e:
        print(f"Error sending stitching command to Flask server: {e}")
   
def start(flask_server_url: str)-> None:
    """
    Main method to run obstacle detection and stitching tasks.
    """
    start_time = time.time_ns()

    if global_stm_path is None:
        print("[Error] global_stm_path is not set. Cannot proceed.")
        return

    for i, obstacle_instructions in enumerate(global_stm_path):
        print(f"Processing obstacle {i + 1} of {len(global_stm_path)}")

        # Send STM commands for the obstacle
        for instruction in obstacle_instructions:
            stm_api.write(instruction.encode())
            acknowledged=False
            while not acknowledged:
                x=None
                while(x!=b'A'):
                    x=stm_api.read()
                    if (x==b'A'):
                        acknowledged=True

        time.sleep(0.75)  # Delay for obstacle detection processing

        # Send the "DETECT" request to the PC Flask server
        #obstacle_id = f"obstacle_{i + 1}"  # Create a unique ID for the obstacle 
        
        detect_obstacle(flask_server_url, global_obstacle_id[i+1] )
        

    # After all obstacles are processed, send the "PERFORM STITCHING" request
    try:
        print("Requesting image stitching...")
        request_stitching(flask_server_url, len(global_stm_path))
    except OSError as e:
        print(f"Error sending stitching command: {e}")

    print(f"Total time for processing: {(time.time_ns() - start_time) / 1e9:.2f} seconds.")



def main():
    # Connect to image API (which is the Flask server on RPi listening for path data)    
    flask_server_url= 'http://192.168.37.29:4005/command'
    flask_thread = Thread(target=app.run, kwargs={'host': '0.0.0.0', 'port': 4005,'threaded':True,'debug': False, 'use_reloader': False})
    flask_thread.daemon = True  # Ensures the thread will terminate if the main program exits
    flask_thread.start()
    
    # Connect to Bluetooth
    print("[Main] Connecting to Android via Bluetooth...")
    bt_api.connect()
# 
#     # Connect to STM
    print("[Main] Connecting to STM board...")
    stm_api.connect()
#     algo_api.start_server()

    # Initialize PC connection and start streaming/receiving\
    initialize(pc)  # 'pc_api' should be your PC communication object

    # URL of the PC server for sending obstacle data
#     pc_url = 'http://192.168.37.29:8000/obstacle_data'  # Adjust the IP address of the PC
    obst_setup = False
    while True:
        # Wait for a message from the Android tablet
        message = bt_api.read()
        
        if message:
            decoded_message = message.decode('utf-8').strip()

            # Print the received message
            print("[Main] Received message from Android:", decoded_message)
            
            if obst_setup and decoded_message.startswith("ALG:START"):
                start(flask_server_url)
                continue
                
            # Parse the message with the new format ALG:x,y,face,id;...
            if decoded_message.startswith("ALG:") and not obst_setup:
                print("[Main] Parsing obstacle data from Android...")
                obstacle_data = parse_obstacle_message(decoded_message)
                
                # Optionally send an acknowledgment back to the tablet
                bt_api.write(f"Received and processed: {obstacle_data}".encode())
                response = requests.post('http://192.168.37.29:4005/obstacle_data', json=obstacle_data)
                if response.status_code == 200: #For testing purposes
                     print("Obstacle data sent successfully")
                     obst_setup = True
                     continue
                else:
                    print("Obstacle data not sent")


        # Check for disconnections and reconnect if necessary
        if bt_api.check_connection():
            print("[Main] Bluetooth connection lost. Trying to reconnect...")
            bt_api.connect()            
        
        if stm_api.check_connection():
            print("[Main] STM connection lost. Trying to reconnect...")
            stm_api.connect()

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
            # Append to obstacles as [x_coord, y_coord, face_direction]
            obstacles.append([x_coord, y_coord, face_direction])

    # Return the formatted dictionary
    return {"obstacles": obstacles}

def parse_path_message(arr):
    if arr is None:
        print("Error: Input array is None")
        return []  # return empty list or handle error as needed

    result = []
    part = []
    
    # Translation map: the movement type with a base value
    translation_map = {
        'forward': ('SF', 10),          # Base 10 for linear forward movement
        'backward': ('SB', 10),         # Base 10 for linear backward movement
        'right_forward': ('RF', 44),    # Base 45 for angular right forward movement
        'right_backward': ('RB', 44),   # Base 45 for angular right backward movement
        'left_forward': ('LF', 44),     # Base 45 for angular left forward movement
        'left_backward': ('LB', 44)     # Base 45 for angular left backward movement
    }
    
    current_command = None
    count = 0  # To accumulate distance or degrees.
    
    for item in arr:
        if item == 'stop':
            # Append the last accumulated command to the current part
            if current_command and count > 0:
                command_prefix, base_value = translation_map[current_command]
                part.append(f"{command_prefix}{count:03d}")
            # If part is not empty, append it to result as a subarray
            if part:
                result.append(part)
            part = []  # Reset part for the next subarray
            current_command = None
            count = 0
        elif item in translation_map:
            if current_command == item:
                command_prefix, base_value = translation_map[item]
                count += base_value  # Add the base value (either 10 or 45) for consecutive commands.
            else:
                # If there's an ongoing command, add it to part before switching
                if current_command and count > 0:
                    command_prefix, base_value = translation_map[current_command]
                    part.append(f"{command_prefix}{count:03d}")
                current_command = item
                command_prefix, base_value = translation_map[item]
                count = base_value  # Start with the base distance or angle.
        else:
            print(f"Unknown path command: {item}")
    
    # Append the last accumulated command to part if any
    if current_command and count > 0:
        command_prefix, base_value = translation_map[current_command]
        part.append(f"{command_prefix}{count:03d}")
    
    # Append the final part if it's not empty
    if part:
        result.append(part)
    
    return result
           

if __name__ == "__main__":
    main()
