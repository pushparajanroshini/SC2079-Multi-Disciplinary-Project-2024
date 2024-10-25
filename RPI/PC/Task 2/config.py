class Config():
    def __init__(self, task1_weights):
        self.conf_threshold = 0.65  # Default confidence threshold
        self.task1_weights = task1_weights  # Single weights file

def get_config():
    #task1_weights = ("C:\\Users\\pushp\\Downloads\\FINALRUNS\\runs100epoch\\content\\trial-1---37-2\\runs\\detect\\train3\\weights\\best(100epochs).pt")  # Replace with your actual weights file name
    task1_weights = ("C:\\Users\\pushp\\Downloads\\FINALRUNS\\runs125epoch\\content\\trial-1---37-3\\runs\\detect\\train\\weights\\best.pt")  # Replace with your actual weights file name
    config = Config(task1_weights)
    return config
