from a5rpiupdatedflag import StreamServer


def stream_server_test(serial_port='/dev/ttyUSB0'):
    server = StreamServer(serial_port)
    server.start(
        resolution=(640, 480),
        framerate=20,
        quality=69,
        is_outdoors=True
    )

stream_server_test()  # Change the serial port as necessary.