import base64
import json  # Import JSON module for data handling
import socket
import time
from threading import Thread

import cv2
import picamera
import serial
from picamera.array import PiRGBArray


class StreamServer:
    # Define constants.
    def define_constants(self):
        self.BUFF_SIZE = 65536
        self.HOST_ADDR = ("192.168.37.37", 5005)  # Listening for stream requests
        self.RESULT_ADDR = ("192.168.37.37", 5006)  # Listening for detection results
        self.REQ_STREAM = b"stream_request"

    def __init__(self, serial_port):
        # Define constants.
        self.define_constants()
        
        # Initialize socket for video stream.
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, self.BUFF_SIZE)
        self.sock.bind(self.HOST_ADDR)
        print(f"Bound stream server to {self.HOST_ADDR}.")
        self.sock.settimeout(1)

        # Initialize socket for receiving detection results.
        self.result_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.result_sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, self.BUFF_SIZE)
        self.result_sock.bind(self.RESULT_ADDR)

        # Initialize STM communication.
        self.ser = serial.Serial(
            port=serial_port,
            baudrate=115200,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            bytesize=serial.EIGHTBITS,
            timeout=1
        )

        # Define client address (used to send stream to).
        self.client_addr = None

        # Start receiving threads (and exit flag).
        self.exit = False
        self.flag = False
        Thread(target=self.receive_stream_requests).start()
        Thread(target=self.listen_for_results).start()

    # Thread to listen for incoming stream requests and set client address accordingly.
    def receive_stream_requests(self):
        while not self.exit:
            try:
                msg, client_addr = self.sock.recvfrom(self.BUFF_SIZE)
                print(f"Received {msg} from {client_addr}.")
                if msg == self.REQ_STREAM:
                    print(f"Redirecting stream to {client_addr}.")
                    self.client_addr = client_addr
            except socket.timeout:
                continue  # Handle timeout gracefully.

    # Thread to listen for detection results from the stream listener.
    def listen_for_results(self):
         
    
        while not self.exit:
#             while not self.flag:
            if self.flag:
                time.sleep(2)
                continue
            try:
                result, _ = self.result_sock.recvfrom(self.BUFF_SIZE)
                result = json.loads(result.decode())  # Decode JSON message
                print(f"Received result: {result}")

                confidence = result.get("confidence", 0)
                class_name = result.get("class", "Unknown")

                print("CONFIDENCE LEVEL: ", confidence)
                print("CLASS: ", class_name)
                #flag = 0  # 0 indicates non-marker, 1 indicates marker detected
                # Check for marker detection
                if class_name == "marker":
                    if confidence > 0.5:  # Example threshold
                        #if flag == 0:  # Only execute instructions if flag is 0
                        self.flag = False
                        print("Marker detected, sending instruction to STM.")
#                         self.send_instruction_to_stm()  # Call the method without parameters
#                         break
                        self.flag = True  # Set flag to 1 to indicate instructions are being executed
                    else:
                        print("Marker detected but confidence is insufficient.")
                    
                #else:
                    #if flag == 1:  # If previously detected marker and now a non-marker is detected
                        #print(f"Detected class is {class_name}. Stopping movement and resetting flag.")
                        #flag = 0  # Reset flag since a non-marker is detected
                        #self.stop_robot()  # Call the method to stop the robot
                    #else:
                       # print(f"Detected non-marker class: {class_name}. No action taken.")

            except socket.timeout:
                # Optionally, handle any specific cleanup here if needed
                print("Socket timeout, checking for new data...")
                continue  # Handle timeout gracefully
            except json.JSONDecodeError:
                print("Error decoding JSON, possibly due to malformed message.")
                continue  # Handle JSON decode errors gracefully
 
    def stop_robot(self):
    # Add logic to stop the robot's movement here
        print("Robot stopped.")
    # Send instruction to STM.


    
    def send_instruction_to_stm(self):
        # Predefined set of instructions to send upon detecting a bullseye.
        instructions = [['S', 'B', '0', '5', '5'], 
                        ['L', 'F', '0', '8', '9'], 
                        ['R', 'F', '1', '7', '8'], 
                        ['S', 'B', '0', '0', '7']]
        
        # Run these instructions in order each time a bullseye is detected.
        for i in range(2):
           for inst in instructions:
                acknowledged = False
                while not acknowledged:
                    self.ser.reset_input_buffer()
                    for item in inst:
                        self.ser.write(b"%b" % f"{item}".encode())
                    print('Instruction sent:', inst)

                    # Wait for acknowledgement from STM.
                    x = None
                    while x != b'A':
                        x = self.ser.readline()
                        if x == b'A':
                            acknowledged = True
                            print('Acknowledgement received from STM:', x)
        time.sleep(2)
            # Optional delay between instructions
#         self.listen_for_results()
 
    # Main server thread to stream video.
    def start(self, resolution=(640, 480), framerate=20, quality=45, is_outdoors=False):
        equalizeHist = False
        # Start main camera.
        with picamera.PiCamera(
            resolution=resolution,
            framerate=framerate,
        ) as cam:
            time.sleep(0.1)
            if is_outdoors:
                cam.exposure_compensation = 25
                cam.exposure_mode = 'backlight'
                cam.awb_mode = 'sunlight'

            cam.hflip = False
            cam.vflip = False

            raw = PiRGBArray(cam, cam.resolution)
            for frame in cam.capture_continuous(raw, format="bgr", use_video_port=True):
                img = frame.array
                if equalizeHist:
                    tmp = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    img = cv2.equalizeHist(tmp)

                # Get encoding.
                buffer = cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1]
                buffer = base64.b64encode(buffer)

                # Send to client address.
                if self.client_addr is not None:
                    try:
                        self.sock.sendto(buffer, self.client_addr)
                    except Exception as e:
                        print(f"Error with frame, skipping: {e}")

                # Reset camera frame.
                raw.truncate(0)

                if self.exit:
                    break

    # Close the server.
    def close(self):
        self.exit = True
        self.ser.close()

# Sample use of this class.
def stream_server_test(serial_port='/dev/ttyUSB0'):
    server = StreamServer(serial_port)
    server.start(
        resolution=(640, 480),
        framerate=20,
        quality=69,
        is_outdoors=True
    )

stream_server_test()  # Change the serial port as necessary.
