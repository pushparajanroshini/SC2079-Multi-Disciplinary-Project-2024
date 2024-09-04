import json
import time

def load_obstacles_from_file():
    with open('obstacles.json', 'r') as f:
        data = json.load(f)
    return data['obstacles'], data['directions']

def monitor_obstacles():
    last_obstacles = None
    last_directions = None
    while True:
        obstacles, directions = load_obstacles_from_file()
        if obstacles != last_obstacles or directions != last_directions:
            print("Obstacles", obstacles)
            print("Directions", directions)

            last_obstacles = obstacles
            last_directions = directions
        time.sleep(1)

if __name__ == "__main__":
    monitor_obstacles()