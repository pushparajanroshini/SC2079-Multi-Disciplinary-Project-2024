import time
from multiprocessing import Manager
from threading import Lock, Thread
from bluetoothapi import BluetoothAPI
from editedstreamserver14oct import StreamServer
from serialapi import SerialAPI
from TCPrpiPC_task2 import PC

class Task2RPI:
    def __init__(self):
        self.prev_image = None
        self.stm = SerialAPI()
        self.pc = PC()
        self.android = BluetoothAPI()
        self.manager = Manager()

        self.process_stm_receive = None
        self.process_pc_receive = None
        self.process_pc_stream = None
        self.process_android_receive = None
        self.android_dropped = self.manager.Event()
        self.host = "192.168.37.37"

        self.lock = Lock()
        self.last_image = None
        self.prev_image = None

        self.num_M = 0
        self.num_obstacle = 1
        self.is_right1 = False # track whether first obstacle was a left or right turn
        self.is_right2 = False # track whether second obstacle was a left or right turn
        self.done_obstacle2 = False # track whether second arrow was seen

        self.on_arrow_callback = None  # callback that takes in a single argument, boolean is_right

        # left and right arrow IDs
        self.LEFT_ARROW_ID = "39"
        self.RIGHT_ARROW_ID = "38"

    def initialize(self):
        try:
            # let stream server start before calling other sockets.
            print("starting stream")
            self.process_pc_stream = Thread(target=self.stream_start)
            self.process_pc_stream.start()  # Start the Stream
            time.sleep(0.1)

            self.stm.connect()
            self.pc.connect()
            self.android.connect()

            self.process_android_receive = Thread(target=self.android_receive)
            self.process_stm_receive = Thread(target=self.stm_receive)
            self.process_pc_receive = Thread(target=self.pc_receive)

            # Start Threads
            self.process_pc_receive.start()  # Receive from PC
            self.process_android_receive.start()  # Receive from android
            self.process_stm_receive.start()  # Receive from PC
        except OSError as e:
            print("Initialization failed: ", e)

    def pc_receive(self) -> None:
        while True:
            try:
                message_rcv = self.pc.receive()
                print(message_rcv)

                if "NONE" in message_rcv:
                    self.set_last_image("NONE")
                else:
                    split_results = message_rcv.split(",")
                    confidence_level = None

                    try:
                        confidence_level = float(split_results[0])
                    except ValueError:
                        confidence_level = None

                    object_id = "NONE"
                    if len(split_results) > 1:
                        object_id = split_results[1]

                    if confidence_level is not None:
                        # Checks if not a marker
                        if object_id not in ["marker", "NONE"]:
                            print("OBJECT ID IS: ", object_id)
                            try:
                                if self.prev_image == None:
                                    # New image detected
                                    self.prev_image = object_id
                                    self.set_last_image(object_id)
                                elif self.prev_image == object_id:
                                    # Do nothing, no need to send since the prev image is the same as current image
                                    self.set_last_image(object_id)
                                    pass
                                else:
                                    # The current image is new
                                    self.prev_image = object_id
                                    self.set_last_image(object_id)
                            except OSError:
                                self.android_dropped.set()
                                print("Bluetooth connection dropped")
                    else:
                        self.set_last_image("NONE")

            except OSError as e:
                print(f"Error in receiving data: {e}")
                break

    def stream_start(self):
        StreamServer().start(framerate=15, quality=45)

    def android_receive(self) -> None:
        print("Went into android receive function")
        while True:
            message_rcv = None
            try:
                message_rcv = self.android.read()
                if message_rcv:
                    decoded_message = message_rcv.decode('utf-8').strip()
                    if decoded_message.startswith("STM:"):
                        print("Beginning Task 2")
                        self.start()

            except OSError:
                self.android_dropped.set()
                print("Bluetooth connection dropped")
            if message_rcv is None:
                continue

    def stm_receive(self) -> None:

        while True:
            messages = self.stm.read()
            print("message from stm:", messages)
            try:
                # A sent after robot leaves starting line
                if messages == b'A':
                    # Keep waiting for image to be detected and recognised
                    print("last image", self.get_last_image())
                    while( self.get_last_image() is None ):
                        time.sleep(0.1)
                    if self.get_last_image() == self.RIGHT_ARROW_ID:  # RIGHT ARROW
                        print("Right arrow detected")
                        self.callback_obstacle1(True)
                        self.stm.write(b'R')
                        self.set_last_image(None)
                        self.pc.send("SEEN")

                    elif self.get_last_image() == self.LEFT_ARROW_ID:  # LEFT ARROW
                        print("Left arrow detected")
                        self.callback_obstacle1(False)
                        self.stm.write(b'L')
                        self.set_last_image(None)
                        self.pc.send("SEEN")
                        
                # B sent after first turn is made        
                if messages == b'B':
                    self.pc.send("OBS2")
                    print("last image", self.get_last_image())
                    while( self.get_last_image() is None ):
                        time.sleep(0.1)
                    if self.get_last_image() == self.RIGHT_ARROW_ID:  # RIGHT ARROW
                            print("Right arrow detected")
                            self.callback_obstacle2(True)
                            instruction= 'R'
                            self.stm.write(instruction.encode())
                            self.pc.send("STITCH")

                    elif self.get_last_image() == self.LEFT_ARROW_ID:  # LEFT ARROW
                        print("Left arrow detected")
                        self.callback_obstacle2(False)
                        instruction= 'L'
                        self.stm.write(instruction.encode())
                        self.pc.send("STITCH")
            except OSError as e:
                print(f"Error in receiving STM data: {e}")

    
    def send_arrow_android(self, obstacle_num, is_right):
        print(f"ARROW,{obstacle_num},{'R' if is_right else 'L'}")
    
    # set this callback it is time to detect an arrow for obstacle 1.
    def callback_obstacle1(self, is_right) -> None:
        self.send_arrow_android(1, is_right)
        with self.lock:
            self.is_right1 = is_right

        self.on_arrow_callback = None  # clear callback.

    # set this callback it is time to detect an arrow for obstacle 2.
    def callback_obstacle2(self, is_right) -> None:
        self.send_arrow_android(2, is_right)
        with self.lock:
            self.done_obstacle2 = True
            self.is_right2 = is_right

        self.on_arrow_callback = None  # clear callback.


    def start(self):
        print("Starting program...")
        print("Sending initial commands to the STM32...")
        self.start_time = time.time_ns()
        self.stm.write(b'S')

    def stop(self):
        """Stops all processes on the RPi and disconnects from Android, STM and PC"""
        self.android.send("STOP") # stop te Android tablet.
        self.pc.send("STITCH") # request a stitch.
        # self.stm.disconnect()
        # self.pc.disconnect()
        # self.android.disconnect()
        # TODO: Add Stream disconnect
        print(f">>>>>>>>>> Ended: {(time.time_ns() - self.start_time) / 1e9:.3f}s. -------------- !")

    def get_last_image(self) -> str:
        print(f"Returning last_image as {self.last_image}")
        return self.last_image

    def set_last_image(self, img) -> None:
        print(f"Setting last_image as {img}")
        with self.lock:
            self.last_image = img

        if self.on_arrow_callback is not None and (
            img == self.RIGHT_ARROW_ID or img == self.LEFT_ARROW_ID
        ):
            
            self.on_arrow_callback(img == self.RIGHT_ARROW_ID)


def main():
    print("# ------------- Running Task 2, RPi ---------------- #")
    task2 = Task2RPI()  # init
    task2.initialize()

if __name__ == "__main__":
    main()