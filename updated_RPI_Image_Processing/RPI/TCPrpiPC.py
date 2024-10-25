import socket
import sys
from typing import Optional
from link import Link

class PC(Link):
    def __init__(self):
        self.host = "192.168.37.37"
        self.port = 5000
        self.connected = False
        self.server_socket = None
        self.client_socket = None

    def connect(self):
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        print("[PC] Socket established successfully")

        # Binding the socket
        try:
            self.server_socket.bind((self.host, self.port))
            print("[PC] Socket binded successfully")
        except socket.error as e:
            print("Socket binding failed:", e)
            self.server_socket.close()
            sys.exit()

        # Establish connection to the PC
        print("[PC] Waiting for PC Connection...")
        try:
            self.server_socket.listen(128)
            print("listening...")
            self.client_socket, client_address = self.server_socket.accept()
            print("PC connected successfully from client address of", client_address)
            self.connected = True
            
        except socket.error as e:
            print("Error in getting server/client socket:", e)

        self.connect = True
        print("PC connected.")

    # Disconnect RPi from PC
    def disconnect(self):
        try:
            self.server_socket.shutdown(socket.SHUT_RDWR)
            self.client_socket.shutdown(socket.SHUT_RDWR)
            self.server_socket.close()
            self.client_socket.close()
            self.server_socket = None
            self.client_socket = None
            self.connected = False
            print("Disconnected from PC successfully")
        except Exception as e:
            print("Failed to disconnected from PC:", e)
        
    # send data to PC
    def send(self, message: str) -> None:
        if not self.connected:
            print("Not connected to any client.")
            return
        
        print("MESSAGE: ", message)
        try:
            message_bytes = message.encode("utf-8")
            self.sock.sendto(message_bytes, self.client_addr)
            print("Sent:", message)
        except Exception as e:
            print("Failed to send message:", e)

    # receive data from PC
    def receive(self) -> Optional[str]:
        try:
            message = self.client_socket.recv(4096)
            #msg, client_addr = self.sock.recvfrom(self.BUFF_SIZE)
            if not message : #check if message is emmpty or none
                print("Empty message received, likely connection is closed")
                self.disconnect()
                return None
            
            decoded_message = message.decode("utf-8").strip()
            if not decoded_message:
                print("Decoded msg is empty")
                return None
            
            return decoded_message
        
        except OSError as e:
            print("Message failed to be received")
            raise e
