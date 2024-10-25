from a5updated3pc import StreamListener


# Result handler.
def handle_result(res, frame):
    if res is None:
        
        return
    print("CONFIDENCE LEVEL: ", res.boxes[0].conf.item())
    print("CLASS: ", res.names[int(res.boxes[0].cls[0].item())])


# Disconnect handler.
def handle_disconnect():
    print("Disconnected.")


# Sample use of this class.
def stream_listener_test():
    # Load the StreamListener class with the weights file.
    listener = StreamListener("C:\\Users\\pushp\\OneDrive\\Desktop\\mdp_version1\\content_data\\content\\datasets\\trial-1---37-4\\runs\\detect\\train\\weights\\best.pt")

    # Pass in the handlers and start stream reading.
    listener.start_stream_read(handle_result, handle_disconnect, conf_threshold=0.65, show_video=True)
    # Release resources on disconnect.
    listener.close()

stream_listener_test()  # Comment this out when actually using!