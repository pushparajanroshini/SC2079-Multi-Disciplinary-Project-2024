import base64
import json  # Import JSON for data handling
import socket
import time  # Import time for handling timing operations

import cv2
import numpy as np
from ultralytics import YOLO


# Used to connect to RPi streaming.
class StreamListener:
    # Define constants.
    def define_constants(self):
        self.BUFF_SIZE = 65536
        self.HOST_ADDR = ("192.168.37.37", 5005)
        self.RESULT_ADDR = ("192.168.37.37", 5006)  # Address to send results back to RPi
        self.REQ_STREAM = b"stream_request"
        self.last_send_time = 0  # Track the last time results were sent

    # Pass in the weights file for use with YOLO.
    def __init__(self, weights):
        # Define constants.
        self.define_constants()

        # Initialise model.
        self.model = YOLO(weights)

        # Initialise socket for receiving video stream.
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, self.BUFF_SIZE)

        # Initialise socket for sending detection results.
        self.result_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

        # Timeout of 3 seconds to signal disconnect.
        self.sock.settimeout(3)

    # Send stream request to socket.
    def req_stream(self):
        print("Sending request to HOST.")
        self.sock.sendto(self.REQ_STREAM, self.HOST_ADDR)

    # Start streaming.
    def start_stream_read(
        self, on_result, on_disconnect, conf_threshold=0.7, show_video=True
    ):
        # Request for stream to be sent to this client.
        self.req_stream()

        while True:
            packet = None
            try:
                packet, _ = self.sock.recvfrom(self.BUFF_SIZE)
            except:
                print("Timeout, ending stream")
                break

            # Decode received packet and run prediction model.
            frame = base64.b64decode(packet)
            npdata = np.frombuffer(frame, dtype=np.uint8)
            frame = cv2.imdecode(npdata, cv2.IMREAD_COLOR)
            res = self.model.predict(
                frame,
                save=False,
                imgsz=frame.shape[1],
                conf=conf_threshold,
                verbose=False,
            )[0]

            # Perform actions based on results.
            annotated_frame = frame
            if len(res.boxes) > 0:
                annotated_frame = res.plot()
                on_result(res, annotated_frame)
                
                # Check if it's time to send detection results
                current_time = time.time()
                if current_time - self.last_send_time >= 10:  # 10 seconds interval
                    self.send_detection_results(res)  # Call function to send results
                    self.last_send_time = current_time  # Update last send time

            else:
                on_result(None, None)

            if show_video:
                cv2.imshow("Stream", annotated_frame)
                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    break

        # Call final disconnect handler.
        on_disconnect()

    # Function to send detection results back to RPi
    def send_detection_results(self, results):
        confidence = results.boxes[0].conf.item()
        class_id = int(results.boxes[0].cls[0].item())
        class_name = results.names[class_id]

        # Check for marker class before sending results
        if class_name != "marker":
            print(f"Detected non-marker class: {class_name}. Not sending results.")
            return  # Do not send results if it's a non-marker

        # Create a JSON object to send back
        result_data = {
            "confidence": confidence,
            "class": class_name
        }

        # Send the JSON data as bytes
        self.result_sock.sendto(json.dumps(result_data).encode(), self.RESULT_ADDR)

    # Release all resources and close.
    def close(self):
        self.sock.close()
        self.result_sock.close()
