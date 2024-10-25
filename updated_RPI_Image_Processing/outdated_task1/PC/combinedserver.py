import json
import socket
import threading
from multiprocessing import Manager
from time import sleep, time_ns

import requests
from Algo_Front import get_path_from_obstacles
from config import get_config
from flask import Flask, jsonify, request
from stitching import add_to_stitching_dict, stitch_images

#sys.path.insert(1, "/home/pi/Desktop/MDP Group 14 Repo/SC2079/RPi")
from stream_listener import StreamListener

app = Flask(__name__)
task_manager = {}

# Shared state for obstacle data
shared_state = {
    'obstacle_data': None,
    'path': None
}

class Task1PC:
    def __init__(self, config):
        self.config = config
        self.manager = Manager()
        self.process_PC_receive = None   #
        self.process_PC_stream = None    #store process that will handle streaming data to or from PC
        self.exit = False
        self.pc_receive_thread = None    #manage receiving data 
        self.stream_thread = None        #stream thread

        # self.pc_dropped = self.manager.Event()
        self.host = "192.168.37.37"
        self.port = 8000
        self.client_socket = None

        print(f"! -- initialising weights file: {config.task1_weights}....")
        self.stream_listener = StreamListener(config.task1_weights)
        self.IMG_BLACKLIST = ["marker"]
        self.prev_image = None    #keep track of last detected image 
        self.img_time_dict = {}   #empty dict to storage image ids and timestamps
        self.time_advance_ns = 0.75e9
        self.time_threshold_ns = 1.5e9
        self.img_pending_arr = []   #empty list to store pending images
        self.stitching_img_dict = {}  #empty dict to store images to be stitched tgt
        self.stitching_arr = []  # to store empty list of image_id's tgt into a collage 
        self.should_stitch = False
        self.stitch_len = 0 # number of images to stitch.

        self.filename = "task1" # filename of collage.
        self.start_time = time_ns()

    def start(self):
        self.pc_receive_thread = threading.Thread(target=self.pc_receive)
        self.stream_thread = threading.Thread(target=self.stream_start)
        self.pc_receive_thread.start()  # Receive from PC
        self.stream_thread.start()  # Start stream

    def stream_start(self):  #responsible for video stream
        self.stream_listener.start_stream_read(
            self.on_result, self.on_disconnect, conf_threshold=self.config.conf_threshold, show_video=False
        )
        
    def on_result(self, result, frame):         #processes results of a detection from a video stream 
        if result is not None:
            names = result.names 

            for box in result.boxes:
                detected_img_id = names[int(box.cls[0].item())]
                detected_conf_level = box.conf.item()
                if detected_img_id in self.IMG_BLACKLIST:
                    continue
            
                self.prev_image = detected_img_id
                add_to_stitching_dict(self.stitching_img_dict, detected_img_id, detected_conf_level, frame)
                
                # Saving the frames into dictionaries
                cur_time = time_ns()
                old_time = cur_time    
                if detected_img_id in self.img_time_dict: #checks detected image ID has been recorded before in img_time_dict
                    old_time = self.img_time_dict[detected_img_id][0] #img_time_dict stores detection timestamps for each ID, old time is retrived 
                      
                self.img_time_dict[detected_img_id] = (old_time, cur_time) #stores both 
                
                rem = len(self.img_pending_arr)
                if rem > 0:   #proceses if there are pending images 
                    max_overlap = 0
                    max_obstacle_id = None

                    #for each pending image, overlap score calculated - compare timestamp of old and cur time to see how much overlap 
                    for i, (obstacle_id, timestamp) in enumerate(self.img_pending_arr):
                        overlap = self.check_timestamp(detected_img_id, timestamp, old_time, cur_time)
                        if overlap > max_overlap:
                            max_overlap = overlap
                            max_obstacle_id = obstacle_id

                    #if image with max overlap(max obstacle id) is found, pair current img id image with pending list that of max obstacle id
                    if max_obstacle_id is not None:
                        self.match_image(max_obstacle_id, detected_img_id)
                        self.img_pending_arr.pop(i)  #new pending image is popped from the pending array

                        #stitch the images if has not reached target 
                        if self.should_stitch and len(self.stitching_arr) >= self.stitch_len:
                            # last image reached.
                            print("Found last image, stitching now...")
                            self.stream_listener.close()
                            self.should_stitch = False
                            stitch_images(self.stitching_arr, self.stitching_img_dict, filename=self.filename)

        elif self.prev_image != "NONE":
            # No object detected, send "NONE" over
            # Upon capture image, if no object is detected -- "NONE", continue to wait until a object is detected (not "NONE")
            self.prev_image = "NONE"

    def on_disconnect(self):
        print("Stream disconnected, disconnect.")
        self.disconnect()

    def connect(self):
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((self.host, self.port))
        except OSError as e:
            print("Error in connecting to PC:", e)

    def disconnect(self):
        try:
            self.exit = True
            self.client_socket.shutdown(socket.SHUT_RDWR)
            self.client_socket.close()
            self.client_socket = None
            print("Disconnected from PC successfully")

        except Exception as e:
            print("Failed to disconnected from PC:", e)

    def interval_overlap(self, int1, int2):
        min1, max1 = int1
        min2, max2 = int2

        return min(max1, max2) - max(min1, min2)

    def check_timestamp(self, img_id, timestamp, old_time, cur_time):
        if img_id in self.stitching_arr:
            return 0     #if image id is alr in the stitching array, function returns - to indicate no overlap should be considered
                         #prevents duplicate images from being stitched or processed again

        #time delays accounts for inconsistencies in image capture - tolerate slight varations
        timestamp_int = (timestamp - self.time_advance_ns, timestamp + self.time_threshold_ns)
        comp_int = (old_time, cur_time)
        overlap = self.interval_overlap(comp_int, timestamp_int)
        return overlap
    
    def match_image(self, obstacle_id, img_id):
        print(f"Matched obstacle ID {obstacle_id} as image ID {img_id}.")
        self.stitching_arr.append(img_id)
        print(f"Images found for stitching: {len(self.stitching_arr)}")
        message_content = f"{obstacle_id},{self.stitching_img_dict[img_id][0]},{img_id}"
        #message content is obstacle id, confidence level of matched image, image id 
        print("Sending:", message_content)
        self.client_socket.send(message_content.encode("utf-8"))


    def pc_receive(self) -> None:
            print("PC Socket connection started successfully")
            self.connect()
            # print("Went into the receive function")
            while not self.exit:
                try:
                    message_rcv = self.client_socket.recv(1024).decode("utf-8")
                    print("Message received from PC:", message_rcv)

                    if not message_rcv:
                        print("PC connection dropped")
                        break

                except OSError as e:
                    print("Error in sending data:", e)
                    break

#Communication with RPI from algo
@app.route('/obstacle_data', methods=['POST'])
def receive_obstacle_data():
    global shared_state
    obstacle_data = request.get_json()
    print("Received obstacle data:", obstacle_data)
    
    # Save obstacle data to shared state
    with threading.Lock():  # Ensuring thread-safe access to shared state
        shared_state['obstacle_data'] = obstacle_data
        # Optionally write to a file
        with open('state.json', 'w') as json_file:
            json.dump(obstacle_data, json_file, indent=4)

    # Run pathfinding algorithm based on obstacle data
    path = get_path_from_obstacles()
    pathjsonify = {"path" : path}
      # Attempt to send path to RPI
    try:
        response = requests.post('http://192.168.37.37:8000/receive_path', json=pathjsonify)
        if response.status_code == 200:
            print("Path sent successfully")
        else:
            print(f"Failed to send path: {response.status_code}, Response: {response.text}")
    except requests.exceptions.RequestException as e:
        print(f"Request failed: {e}")
        
    return jsonify({'path': path})



# Flask route to start and stop tasks
@app.route("/start_task", methods=["POST"])
def start_task():
    """
    API route to start Task 1 PC via HTTP POST.
    """
    if "task1_pc" in task_manager:
        return "Task 1 PC already started", 400
    else:
        # Use get_config to retrieve the configuration for Task1PC
        #config = get_config()
        global config
        # Initialize the Task1PC instance with the correct config
        task1_pc_instance = Task1PC(config)
        
        # Store the Task1PC instance inside the task_manager
        task_manager["task1_pc"] = task1_pc_instance
        
        # Run the main function on a separate thread to start Task1PC
        threading.Thread(target=main, args=(config,)).start()
        return "Task 1 PC started successfully" 
    
@app.route("/stop_task", methods=["POST"])
def stop_task():
    """
    API route to stop Task 1 PC via HTTP POST.
    """
    if "task1_pc" in task_manager:
        task_manager["task1_pc"].disconnect()
        del task_manager["task1_pc"]
        return "Task 1 PC stopped", 200
    else:
        return "Task 1 PC is not running", 400


# Flask route to handle "DETECT" and "PERFORM STITCHING" commands
@app.route("/command", methods=["POST"])
def handle_command():
    try:
        print("Received /command request")
        print("Request headers: {request.headers}")
        print("Request data: {request.data}")
        data = request.json
        print(f"Request data: {data}")
        task = data.get("task")
        print(f"Task: {task}")
        task1_pc = task_manager.get("task1_pc")
        

        if not task1_pc:
            return jsonify({"status": "error", "message": "Task1PC not found"}), 400
        
        if task == "DETECT":
            obstacle_id = data.get("obstacle_id")
            timestamp = time_ns()

            max_overlap = 0
            max_img_id = None
            for img_id, (old_time, cur_time) in task1_pc.img_time_dict.items():
                overlap = task1_pc.check_timestamp(img_id, timestamp, old_time, cur_time)
                print(f"overlap: {overlap}, max overlap: {max_overlap}")
                if overlap > 0 and overlap >= max_overlap:
                    print(f"replacing max overlap with {overlap}")
                    max_overlap = overlap
                    max_img_id = img_id           
                        
                        
            if max_img_id is not None:
                task1_pc.match_image(obstacle_id, max_img_id)
                #del task1_pc.img_time_dict[max_img_id]
            else:
                task1_pc.img_pending_arr.append((obstacle_id, timestamp))

            return jsonify({"status": "Detection processed"}), 200

        elif task == "PERFORM STITCHING" :
            task1_pc.stitch_len = data.get("stitch_len", 0)
            # perform stitching
            if len(task1_pc.stitching_arr) < task1_pc.stitch_len:
                print("Stitch request received, wait for completion...")
                task1_pc.should_stitch = True
                sleep(task1_pc.time_threshold_ns * 2e-9)
                if task1_pc.should_stitch:
                    stitch_images(task1_pc.stitching_arr, task1_pc.stitching_img_dict, filename=task1_pc.filename)
            else:
                print("All images present, stitching now...")
                task1_pc.stream_listener.close()
                stitch_images(task1_pc.stitching_arr, task1_pc.stitching_img_dict, filename=task1_pc.filename)
                    
            return jsonify({"status": "Stitching completed"}), 200

    except Exception as e:
        print(f"Error: {e}")
        return jsonify({"status": "error", "message": str(e)}), 500

    
@app.route('/')
def home():
    return "Welcome to the Flask app!"

config = None

def main():

    global config
    config = get_config()
    print("# ------------- Running Task 1, PC ---------------- #")
    # Initialize and store the Task1PC instance inside the task_manager
    task_manager["task1_pc"] = Task1PC(config)  #repeated in start_task
    
    # Start the Task1PC instance for handling image streaming and processing in a separate thread
    task_thread = threading.Thread(target=task_manager["task1_pc"].start)
    task_thread.start()

    print("Task 1 PC started successfully.")

    # Start the Flask server to handle incoming HTTP commands
    app.run(host="0.0.0.0", port=8000)

if __name__ == "__main__":
    main()

#make sure images from continous detection seq are grped tgt meaning similar timestamps diff image ids
#overlap- check timestamp ensures same image id has not been detected too close to each