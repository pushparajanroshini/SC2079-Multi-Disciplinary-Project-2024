import json
import time
import math
import heapq
from queue import PriorityQueue
from typing import List, Tuple
import matplotlib.pyplot as plt
import numpy as np

GRID_SIZE = 20
OBSTACLE_RADIUS = 1.5
CELL_SIZE = 1.0
start_position = [1.5,1.5,90]

grid = [[True for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

global_obstacles = [[16, 17, "L"]]

EDGE_MARGIN = 1.0
OBSTACLE_MARGIN = 1.5
PHOTO_DISTANCE = 2.0
ANGLE_TOLERANCE = 15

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
            global_obstacles = (obstacles, directions)
            last_obstacles = obstacles
            last_directions = directions
        time.sleep(1)

def get_obstacles():
    obstacles, directions = load_obstacles_from_file()
    coordinates = []
    for i in range(len(obstacles)):
        coordinates.append([obstacles[i][0],obstacles[i][1],directions[i]])
    return coordinates

def mark_invalid_cells(grid, obstacles, edge_margin=EDGE_MARGIN, obstacle_margin=OBSTACLE_MARGIN):
    """
    Mark cells as invalid based on obstacle positions and map boundaries.
    Edges have a 10cm margin, obstacles have a 15cm margin.
    """
    # Mark invalid edge regions
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if i < edge_margin or i >= GRID_SIZE - edge_margin or j < edge_margin or j >= GRID_SIZE - edge_margin:
                grid[i][j] = False

    # Mark invalid obstacle regions (accounting for 1.5 grid cells margin)
    for obs_y, obs_x, _ in obstacles:
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                distance = math.sqrt((i - obs_x)**2 + (j - obs_y)**2)
                if distance < (1 + obstacle_margin):  # 1 grid + 1.5 margin
                    grid[i][j] = False

def print_grid(grid, obstacles):
    """
    Print the grid in square format, marking obstacles and invalid areas.
    Obstacles: "O", Invalid areas: "X", Valid areas: "0".
    """
    for i in range(GRID_SIZE - 1, -1, -1):
        row = []
        for j in range(GRID_SIZE):
            if (i, j) in obstacles:
                row.append("O")
            elif not grid[i][j]:
                row.append("X")
            else:
                row.append("0")
        print(" ".join(row))

def get_photo_point(obstacle_x, obstacle_y, obstacle_direction):
    """
    Generate a photo point based on the obstacle position and direction.
    """
    if obstacle_direction == 180 or obstacle_direction == "L":
        photo_x = obstacle_x - PHOTO_DISTANCE
        photo_y = obstacle_y
        angle = 0  # Camera facing right
    elif obstacle_direction == 0 or obstacle_direction == "R":
        photo_x = obstacle_x + PHOTO_DISTANCE
        photo_y = obstacle_y
        angle = 180  # Camera facing left
    elif obstacle_direction == 90 or obstacle_direction == "U":
        photo_x = obstacle_x
        photo_y = obstacle_y + PHOTO_DISTANCE
        angle_range = 270  # Camera facing down
    elif obstacle_direction == 270 or obstacle_direction == "D":
        photo_x = obstacle_x
        photo_y = obstacle_y - PHOTO_DISTANCE
        angle_range = 90  # Camera facing up
    else:
        raise ValueError("Invalid obstacle direction")
    return [photo_x, photo_y, angle]


RADIUS = 25
STEP_ANGLE = 45
TURN_DISPLACEMENT_ANGLE = 22.5
TURN_DISPLACEMENT = 1.9135433101970804
STEP_SIZE = 1

def move_forward(x, y, theta, step=STEP_SIZE):
    """Move forward."""
    theta_rad = math.radians(theta)
    new_x = x + step * math.cos(theta_rad)
    new_y = y + step * math.sin(theta_rad)
    return new_x, new_y, theta

def move_backward(x, y, theta, step=STEP_SIZE):
    """Move backward."""
    theta_rad = math.radians(theta)
    new_x = x - step * math.cos(theta_rad)
    new_y = y - step * math.sin(theta_rad)
    return new_x, new_y, theta

def turn_left_forward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn left and move forward."""
    new_theta = theta + step_angle
    theta_rad = math.radians(theta+TURN_DISPLACEMENT_ANGLE)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_left_backward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn left and move backward."""
    new_theta = theta - step_angle
    theta_rad = math.radians(theta - TURN_DISPLACEMENT_ANGLE + 180)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_right_forward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn right and move forward."""
    new_theta = theta - step_angle
    theta_rad = math.radians(theta - TURN_DISPLACEMENT_ANGLE)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_right_backward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn right and move backward."""
    new_theta = theta + step_angle
    theta_rad = math.radians(theta + TURN_DISPLACEMENT_ANGLE - 180)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def heuristic_distance(x1, y1, x2, y2):
    diag = min(abs(x1 - x2), abs(y1 - y2))
    return diag + abs(x1 - x2) + abs(y1 - y2)

def heuristic_angle(theta1, theta2):
    return 10 * abs(theta1 - theta2)

def is_valid(x, y, grid):
    grid_x = int(math.floor(x))
    grid_y = int(math.floor(y))
    if 1 <= grid_x < len(grid) and 1 <= grid_y < len(grid[0]):
        return grid[grid_x][grid_y] != False
    return False

cost_straight = 1
cost_turn = 10

def get_movement_cost(action):
    if action in ['forward', 'backward']:
        return cost_straight
    elif action in ['left_forward', 'right_forward', 'left_backward', 'right_backward']:
        return cost_turn
    else:
        return float('inf')

def a_star_search(start, goal, grid):
    open_list = PriorityQueue()
    cost = {}
    backtrack_path = {}  # Stores path nodes
    backtrack_move = {}  # Stores movement steps

    start_node = (start[0], start[1], start[2])  # (x, y, theta)
    goal_node = (goal[0], goal[1], goal[2])

    open_list.put((0, start_node))
    cost[start_node] = 0
    backtrack_path[start_node] = None
    backtrack_move[start_node] = None

    while not open_list.empty():
        _, current_node = open_list.get()
        x, y, theta = current_node

        if heuristic_distance(x, y, goal[0], goal[1]) < 0.5 and heuristic_angle(theta, goal[2]) < 15:
            return reconstruct_path(backtrack_path, backtrack_move, current_node)

        for action in ['forward', 'backward', 'left_forward', 'right_forward', 'left_backward', 'right_backward']:
            new_x, new_y, new_theta = move(x, y, theta, action)
            if not is_valid(new_x, new_y, grid):
                continue

            new_cost = cost[current_node] + get_movement_cost(action)
            new_node = (new_x, new_y, new_theta)

            if new_node not in cost or new_cost < cost[new_node]:
                cost[new_node] = new_cost
                priority = new_cost + heuristic_distance(new_x, new_y, goal[0], goal[1]) + heuristic_angle(new_theta, goal[2])
                open_list.put((priority, new_node))
                backtrack_path[new_node] = current_node
                backtrack_move[new_node] = action

    return None

def reconstruct_path(backtrack_path, backtrack_move, end_node):
    path = []
    moves = []
    while end_node:
        path.append(end_node)
        moves.append(backtrack_move[end_node])
        end_node = backtrack_path[end_node]
    path.reverse()
    moves.reverse()
    return path, moves

def move(x, y, theta, action):
    if action == 'forward':
        return move_forward(x, y, theta)
    elif action == 'backward':
        return move_backward(x, y, theta)
    elif action == 'left_forward':
        return turn_left_forward(x, y, theta)
    elif action == 'right_forward':
        return turn_right_forward(x, y, theta)
    elif action == 'left_backward':
        return turn_left_backward(x, y, theta)
    elif action == 'right_backward':
        return turn_right_backward(x, y, theta)

start = (1.5, 1.5, 90)
goal = get_photo_point(global_obstacles[0][0], global_obstacles[0][1], global_obstacles[0][2])
print(goal)

grid = [['.' for _ in range(20)] for _ in range(20)]
mark_invalid_cells(grid, global_obstacles, edge_margin=EDGE_MARGIN, obstacle_margin=OBSTACLE_MARGIN)
print_grid(grid, global_obstacles)

path, moves = a_star_search(start, goal, grid)
if path:
    print("path found:")
    for node, action in zip(path, moves):
        print(f"position: {node}, move: {action}")
else:
    print("No path found")

x = [pos[0] for pos in path]
y = [pos[1] for pos in path]
angles = [pos[2] for pos in path]

# Plot the path
plt.figure(figsize=(8, 8))

# Plot start and end
plt.plot(x[0], y[0], 'go', label='Start', markersize=10)  # Start: green
plt.plot(x[-1], y[-1], 'ro', label='End', markersize=10)  # End: red

# Draw the path
plt.plot(x, y, 'b-', label='Path')  # Blue line for the path

# Draw arrows for direction
dx = np.cos(np.radians(angles))
dy = np.sin(np.radians(angles))

plt.quiver(x, y, dx, dy, angles='xy', scale_units='xy', scale=1, color='r', label='Direction')

# Annotate each path point with action and position
for i, (xi, yi, move) in enumerate(zip(x, y, moves)):
    plt.text(xi, yi, f'{move}', fontsize=9, ha='right', color='black')
    plt.text(xi, yi - 0.5, f'({xi:.1f}, {yi:.1f})', fontsize=8, ha='center', color='blue')

# Set plot limits
plt.xlim(0, 20)
plt.ylim(0, 20)

# Add legend and title
plt.legend()
plt.title("Vehicle Path with Directions and Moves")

# Show the plot
plt.grid(True)
plt.gca().set_aspect('equal', adjustable='box')
plt.show()
