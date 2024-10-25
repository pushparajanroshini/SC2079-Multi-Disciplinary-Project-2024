# import pyshine as ps
import socket
import sys
import time
from multiprocessing import Manager, Process
from pathlib import Path
from threading import Thread

sys.path.insert(1, "/home/raspberrypi/Desktop/MDP Group 14 Repo/SC2079/RPi")

from stream_server import StreamServer


class Task1RPI:
    def __init__(self, config):
        self.config = config

        self.obstacle_dict = {}  # Obstacle Dict
        self.robot = None  # Robot
        self.prev_image = None
        #self.stm = STM()
        #self.android = Android()
        # self.android = AndroidDummy()
        self.pc = PC()
        self.manager = Manager()
        self.process_stm_receive = None
        self.process_pc_receive = None
        self.process_pc_stream = None
        self.process_android_receive = None
        self.android_dropped = self.manager.Event()
        self.host = "192.168.37.37"
        self.port = 5000
        #self.conf = Configuration(host="http://192.168.14.13:5001")
       # self.pathfinding_api = PathfindingApi(api_client=ApiClient(configuration=self.conf))
        self.last_image = None
        self.prev_image = None
        self.STM_Stopped = False

        self.start_time = 0
        self.drive_speed = 40 if config.is_outdoors else 55
        self.drive_angle = 25
    def initialize(self):
        try:
            # let stream server start before calling other sockets.
            self.process_pc_stream = Thread(target=self.stream_start)
            self.process_pc_stream.start()  # Start the Stream
            time.sleep(0.1)

            self.stm.connect()
            self.pc.connect()
            self.android.connect()

            print("PC Successfully connected through socket")
            self.process_android_receive = Thread(target=self.android_receive)
            self.process_stm_receive = Thread(target=self.stm_receive)
            self.process_pc_receive = Thread(target=self.pc_receive)

            # Start Threads
            self.process_pc_receive.start()  # Receive from PC
            self.process_android_receive.start()  # Receive from android
            self.process_stm_receive.start()  # Receive from PC

            # Manual init
            # self.manual_init()

        except OSError as e:
            print("Initialization failed: ", e)

   
    def pc_receive(self) -> None:
        while True:
            try:
                message_rcv = self.pc.receive()
                print(f"Received from PC: {message_rcv}")
                if "NONE" in message_rcv:
                    self.set_last_image("NONE")
                else:
                    msg_split = message_rcv.split(",")
                    if len(msg_split) != 3:
                        continue

                    obstacle_id, conf_str, object_id = msg_split
                    confidence_level = None

                    try:
                        confidence_level = float(conf_str)
                    except ValueError:
                        confidence_level = None

                    print("OBJECT ID:", object_id)

                    if confidence_level is not None:
                        self.android.send(f"TARGET,{obstacle_id},{object_id}")

            except OSError as e:
                print(f"Error in receiving data: {e}")
                break

    def stream_start(self):
        StreamServer().start(framerate=15, quality=45, is_outdoors=self.config.is_outdoors)

    

   

    def stop(self):
        """Stops all processes on the RPi and disconnects from Android, STM and PC"""
        time.sleep(0.2)
        self.android.send("STOP")
        # self.android.disconnect()
        # self.stm.disconnect()
        # self.pc.disconnect()
        # TODO: Add Stream disconnect/end
        print("Program Ended\n")

    def start(self):
        

        self.start_time = time.time_ns()
        print("! Sending request to API...")
       
        
        print(f"! Request completed in {(time.time_ns() - self.start_time) / 1e9:.3f}s.")
        segments = response.segments
        for i, segment in enumerate(segments):
            print(f"On segment {i+1} of {len(segments)}:")
            self.set_stm_stop(False)  # Reset to false upon starting the new segment

            # print("PATH ", i, ": ", segment.path.actual_instance)
            # print("Segment ", i, ": ", segment.instructions)
            print("SEGMENT NUMBER ", i)
            i = i + 1

            
            print("STM Command sent successfully...")
            while not self.get_stm_stop():
                # Wait until the STM has execute all the commands and stopped (True), then wait x seconds to recognise image
                pass

            time.sleep(0.75)
            print("STM stopped, sending time of capture...")
            self.pc.send(
                f"DETECT,{segment.image_id}"
            )

        print(f">>>>>>>>>>>> Completed in {(time.time_ns() - self.start_time) / 1e9:.2f} seconds.")
        try:
            print("request stitch")
            self.pc.send(f"PERFORM STITCHING,{len(segments)}")
        except OSError as e:
            print("Error in sending stitching command to PC: " + e)

        self.stop()

    def get_last_image(self) -> str:
        print(f"Returning last_image as {self.last_image}")
        return self.last_image

    def set_last_image(self, img) -> None:
        print(f"Setting last_image as {self.last_image}")
        self.last_image = img

    def set_stm_stop(self, val) -> None:
        self.STM_Stopped = val

    def get_stm_stop(self) -> bool:
        return self.STM_Stopped


def main(config):
    print("# ------------- Running Task 1, RPi ---------------- #")
    print(f"You are {'out' if config.is_outdoors else 'in'}doors.")
    task1 = Task1RPI(config)  # init
    task1.initialize()