import socket
import sys
from typing import Optional
from serialapi import SerialAPI
from link import Link


class PC(Link):
    def __init__(self):
        self.host = "192.168.37.37"
        self.port = 5500
        self.connected = False
        self.server_socket = None
        self.client_socket = None
        self.stm_serial = SerialAPI()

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
            
        self.stm_serial.connect()
        print("[STM] Connected to STM via serial.")
        
    # Disconnect RPi from PC
    def disconnect(self):
        try:
            if self.client_socket:
                self.server_socket.shutdown(socket.SHUT_RDWR)
                self.client_socket.close()
            if self.server_socket:
                self.server_socket.close()
                
            self.connected = False
            print("Disconnected from PC successfully")
        except Exception as e:
            print("Failed to disconnected from PC:", e)
        
        self.stm_serial.disconnect()

    # send data to PC
    def send(self, message: str) -> None:
        if not self.connected:
            print("Not connected to any client.")
            return
        
        print("MESSAGE: ", message)
        try:
            message_bytes = message.encode("utf-8")
            self.client_socket.send(message_bytes)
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
            
            #print("Message received from pc:", message)
            return decoded_message
        
        except OSError as e:
            print("Message failed to be received")
            raise e
        
    def receive_stm(self) -> Optional[str]:
        try:
            message = self.stm_serial.read()
            if message:
                decoded_message = message.decode("utf-8").strip()
                print(f"[STM] Message received from STM: {decoded_message}")
                return decoded_message
            else:
                print("[STM] No message received from STM.")
                return None
        except Exception as e:
            print("Message failed to be received from STM: {e}")
            return None
        
