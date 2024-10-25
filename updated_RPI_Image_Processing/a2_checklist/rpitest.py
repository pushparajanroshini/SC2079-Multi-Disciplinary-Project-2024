import base64
import socket
import time
from threading import Thread
import cv2
import picamera
from picamera.array import PiRGBArray


class StreamServer:
    # define constants.
    def define_constants(self):
        self.BUFF_SIZE = 65536
        self.HOST_ADDR = ("192.168.37.37", 5005)  # For video streaming (UDP)
        self.REQ_STREAM = b"stream_request"
        self.MESSAGE_PORT = 6006  # New port for message handling (TCP)

    def __init__(self):
        # define constants.
        self.define_constants()

        # initialise socket for streaming.
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, self.BUFF_SIZE)
        self.sock.bind(self.HOST_ADDR)
        print(f"Bound stream server to {self.HOST_ADDR}.")
        self.sock.settimeout(1)

        # initialise socket for message receiving.
        self.message_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.message_sock.bind(("192.168.37.37", self.MESSAGE_PORT))
        self.message_sock.listen(5)
        print(f"Message server listening on port {self.MESSAGE_PORT}.")

        # define client address (used to send stream to).
        self.client_addr = None

        # start receiving threads (and exit flag).
        self.exit = False
        Thread(target=self.receive_proc).start()
        Thread(target=self.message_listener).start()

    # thread process to listen to incoming stream requests, and set client address accordingly.
    def receive_proc(self):
        while not self.exit:
            try:
                msg, client_addr = self.sock.recvfrom(self.BUFF_SIZE)
                print(f"Received {msg} from {client_addr}.")
                if msg == self.REQ_STREAM:
                    print(f"Redirecting stream to {client_addr}.")
                    self.client_addr = client_addr
            except:
                pass

    # thread to listen for incoming messages on a TCP socket.
    def message_listener(self):
        while not self.exit:
            try:
                # accept a new connection from a client
                client_conn, client_addr = self.message_sock.accept()
                print(f"Connected to {client_addr} for message handling.")

                # receive the message
                message = client_conn.recv(1024).decode("utf-8")
                print(f"Received message: {message}")

                # send a response back to the client
                response = "Message received!"
                client_conn.send(response.encode("utf-8"))

                # close the connection
                client_conn.close()

            except socket.error as e:
                print(f"Message receiving error: {e}")

    # main server thread for streaming.
    def start(self, resolution=(640, 480), framerate=20, quality=45, is_outdoors=False):
        equalizeHist = False
        # start main camera.
        with picamera.PiCamera(
            resolution=resolution,
            framerate=framerate,
        ) as cam:
            time.sleep(0.1)
            if is_outdoors:
                cam.exposure_compensation = 25
                cam.exposure_mode = "backlight"
                cam.awb_mode = "sunlight"

            cam.hflip = False
            cam.vflip = False

            raw = PiRGBArray(cam, cam.resolution)
            for frame in cam.capture_continuous(raw, format="bgr", use_video_port=True):
                img = frame.array
                if equalizeHist:
                    tmp = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                    img = cv2.equalizeHist(tmp)

                # get encoding.
                buffer = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[
                    1
                ]
                # encode in base64 for further compression.
                buffer = base64.b64encode(buffer)
                # send to client address.
                if not self.client_addr is None:
                    buf_len = len(buffer)
                    if buf_len < self.BUFF_SIZE:
                        try:
                            self.sock.sendto(buffer, self.client_addr)
                        except:
                            print(f"Error with frame, skipping.")
                    else:
                        print(f"Frame too long, skipping: {buf_len}")
                # reset camera frame.
                raw.truncate(0)

                if self.exit:
                    break

    # close the server.
    def close(self):
        self.exit = True
        self.sock.close()
        self.message_sock.close()
