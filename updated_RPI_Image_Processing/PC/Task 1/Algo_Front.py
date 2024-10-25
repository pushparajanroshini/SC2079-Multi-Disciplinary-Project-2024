import heapq
import json
import math
import time
from itertools import permutations
from queue import PriorityQueue
from typing import List, Tuple

import flask
import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np

# Grid parameters 
GRID_SIZE = 40
OBSTACLE_RADIUS = 1.5
CELL_SIZE = 1.0
start_position = [1.5,1.5,90]

grid = [[True for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]


EDGE_MARGIN = 1.0
OBSTACLE_MARGIN = 1.0
PHOTO_DISTANCE = 2.7
ANGLE_TOLERANCE = 15



def load_obstacles_from_state_file(filename="state.json"):
    # Read the state.json file
    with open(filename, 'r') as f:
        data = json.load(f)

    # Extract only the obstacles, ignoring the robot
    obstacles_raw = data['obstacles']

    # Format the obstacles and unpack correctly as (x, y, direction)
    obstacles = [(obs[0], obs[1], obs[2]) for obs in obstacles_raw]

    return obstacles


# Example usage
# global_obstacles = load_obstacles_from_state_file()
# print("Loaded obstacles:", global_obstacles)

def mark_invalid_cells(grid, obstacles):
    """
    Marks invalid cells in a 40x40 grid based on obstacles and edge distance.
    Each cell represents 5cm, so obstacle invalid range is 20cm (4 cells) and edge invalid range is 15cm (3 cells).
    """
    # Iterate through each obstacle
    for obs_x, obs_y, _ in obstacles:
        # Convert obstacle center to 40x40 grid (each obstacle center is +0.5 in the original grid)
        obs_center_x = (obs_x + 0.5) * 2  # Convert to 40x40 grid (5cm per cell)
        obs_center_y = (obs_y + 0.5) * 2

        # Mark cells within 4 units (20cm) of the obstacle center as invalid
        for i in range(-4, 5):
            for j in range(-4, 5):
                new_x = int(obs_center_x + i)
                new_y = int(obs_center_y + j)

                # Ensure we're within bounds of the grid
                if 0 <= new_x < 40 and 0 <= new_y < 40:
                    # Mark this cell as invalid if within 4-cell radius (20cm)
                    if math.sqrt(i**2 + j**2) <= 4.2:
                        grid[new_y][new_x] = False

    # Mark cells within 3 units (15cm) of the edges as invalid
    for i in range(40):
        for j in range(40):
            if i < 3 or i > 36 or j < 3 or j > 36:
                grid[j][i] = False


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
    if obstacle_direction == 180 or obstacle_direction == "W":
        photo_x = obstacle_x - PHOTO_DISTANCE
        photo_y = obstacle_y + 0.5
        angle = 0  # Camera facing right
    elif obstacle_direction == 0 or obstacle_direction == "E":
        photo_x = obstacle_x + PHOTO_DISTANCE
        photo_y = obstacle_y  + 0.5
        angle = 180  # Camera facing left
    elif obstacle_direction == 90 or obstacle_direction == "N":
        photo_x = obstacle_x + 0.5
        photo_y = obstacle_y + PHOTO_DISTANCE
        angle = 270  # Camera facing down
    elif obstacle_direction == 270 or obstacle_direction == "S":
        photo_x = obstacle_x + 0.5
        photo_y = obstacle_y - PHOTO_DISTANCE
        angle = 90  # Camera facing up
    else:
        raise ValueError("Invalid obstacle direction")
    return [photo_x, photo_y, angle]


RADIUS = 25
STEP_ANGLE = 45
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

LF_TURN_DISPLACEMENT_ANGLE = 42
LF_TURN_DISPLACEMENT = 2.41

def turn_left_forward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn left and move forward."""
    new_theta = theta + step_angle
    theta_rad = math.radians(theta+LF_TURN_DISPLACEMENT_ANGLE)
    dx = LF_TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = LF_TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

LB_TURN_DISPLACEMENT_ANGLE = 2.61
LB_TURN_DISPLACEMENT = 2.202

def turn_left_backward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn left and move backward."""
    new_theta = theta - step_angle
    theta_rad = math.radians(theta - LB_TURN_DISPLACEMENT_ANGLE + 180)
    dx = LB_TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = LB_TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

RF_TURN_DISPLACEMENT_ANGLE = 42
RF_TURN_DISPLACEMENT = 2.41

def turn_right_forward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn right and move forward."""
    new_theta = theta - step_angle
    theta_rad = math.radians(theta - RF_TURN_DISPLACEMENT_ANGLE)
    dx = RF_TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = RF_TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

RB_TURN_DISPLACEMENT_ANGLE = 4.76
RB_TURN_DISPLACEMENT = 2.408

def turn_right_backward(x, y, theta, step_angle=STEP_ANGLE):
    """Turn right and move backward."""
    new_theta = theta + step_angle
    theta_rad = math.radians(theta + RB_TURN_DISPLACEMENT_ANGLE - 180)
    dx = RB_TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = RB_TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def heuristic_distance(x1, y1, x2, y2):
    #diag = min(abs(x1 - x2), abs(y1 - y2))
    #return diag + abs(x1 - x2) + abs(y1 - y2)
    return math.sqrt((x1-x2)**2+(y1-y2)**2)

def heuristic_angle(theta1, theta2):
    return abs(theta1 - theta2)

def is_valid(x, y, grid):
    """
    Checks if the position (x, y) is valid in a 40x40 grid.
    Converts from 20x20 grid to 40x40 grid (each original grid cell represents 10cm, each new cell represents 5cm).
    """
    # Convert the coordinates from 20x20 scale to 40x40 scale
    grid_x = int(math.floor(x * 2))  # x*2 converts from 10cm per cell to 5cm per cell
    grid_y = int(math.floor(y * 2))

    # Check bounds and return the validity based on the grid
    if 0 <= grid_x < 40 and 0 <= grid_y < 40:
        return grid[grid_y][grid_x] != False
    return False

cost_straight = 1
cost_turn = 30

def get_movement_cost(action):
    if action in ['forward', 'backward']:
        return cost_straight
    elif action in ['left_forward', 'right_forward', 'left_backward', 'right_backward']:
        return cost_turn
    else:
        return float('inf')

def valid_photo_point(x,y,goal):
    front_distance = 0.7
    back_distance = 1.0
    side_distance = 0.5
    if goal[2] == 0:
        if goal[0]-back_distance <= x <= goal[0] + front_distance and goal[1]-side_distance <= y <= goal[1]+side_distance:
            return True
        return False
    elif goal[2] == 90:
        if goal[1]-back_distance <= y <= goal[1] + front_distance and goal[0]-side_distance <= x <= goal[0]+side_distance:
            return True
        return False
    elif goal[2] == 180:
        if goal[0]-front_distance <= x <= goal[0] + back_distance and goal[1]-side_distance <= y <= goal[1]+side_distance:
            return True
        return False
    elif goal[2] == 270:
        if goal[1]-front_distance <= y <= goal[1] + back_distance and goal[0]-side_distance <= x <= goal[0]+side_distance:
            return True
        return False
    return False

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

        # Check if we've reached the goal
        if valid_photo_point(x, y, goal) and heuristic_angle(theta, goal[2]) < 15:
            total_cost = cost[current_node]  # Get the total cost to reach the goal
            path, moves = reconstruct_path(backtrack_path, backtrack_move, current_node)
            print(x,y)
            return path, moves, total_cost, x, y  # Return the total cost as well

        # Explore the neighboring nodes
        for action in ['forward', 'backward', 'left_forward', 'right_forward', 'left_backward', 'right_backward']:
            new_x, new_y, new_theta = move(x, y, theta, action)
            if not is_valid(new_x, new_y, grid):
                continue

            new_cost = cost[current_node] + get_movement_cost(action)
            new_node = (new_x, new_y, new_theta)

            if new_node not in cost or new_cost < cost[new_node]:
                cost[new_node] = new_cost
                priority = new_cost + heuristic_distance(new_x, new_y, goal[0], goal[1]) + 0.5 * heuristic_angle(new_theta, goal[2])
                open_list.put((priority, new_node))
                backtrack_path[new_node] = current_node
                backtrack_move[new_node] = action

    return None, None, None, None, None  # If no path is found, return None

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

def get_all_points(global_obstacles):
    points = [[1.5, 1.5, 90]] # Including the start point
    for obstacle in global_obstacles:
        print(obstacle)
        x, y, direction = obstacle
        photo_point = get_photo_point(x, y, direction)
        points.append(photo_point) # Generate the photo points for each obstacle
    #print("Points (including start and photo points):", points)
    return points

#points = get_all_points(global_obstacles)


def calculate_distance_matrix(points, grid):
    num_points = len(points)
    distance_matrix = [[0 for _ in range(num_points)] for _ in range(num_points)]

    for i in range(num_points):
        for j in range(i + 1, num_points):
            # Run A* to find the distance between points[i] and points[j]
            path, moves, total_cost, x, y = a_star_search(points[i], points[j], grid)
            if path:
                distance_matrix[i][j] = total_cost
                distance_matrix[j][i] = total_cost  # Symmetric distance
            else:
                distance_matrix[i][j] = float('inf')  # If no path found
                distance_matrix[j][i] = float('inf')
            print(distance_matrix)
    return distance_matrix


def calculate_path_distance(path, distance_matrix):
    total_distance = 0
    for i in range(len(path) - 1):
        total_distance += distance_matrix[path[i]][path[i + 1]]
    return total_distance


def find_shortest_hamiltonian_path(distance_matrix):
    num_points = len(distance_matrix)
    min_distance = float('inf')
    best_path = None

    # Try all permutations of points (excluding the start point)
    for perm in permutations(range(1, num_points)):
        path = [0] + list(perm)  # Start at point 0
        distance = calculate_path_distance(path, distance_matrix)
        if distance < min_distance:
            min_distance = distance
            best_path = path
    print(best_path)

    return best_path, min_distance






# Function to traverse the best Hamiltonian path
def traverse_best_path_with_tolerance(best_path, points, grid):
    distances = []
    movements = []
    total_cost = 0
    current_position = points[0]  # Start at the initial position (start point)

    for i in range(1, len(best_path)):
        goal_point = points[best_path[i]]

        # Run A* search to get the path and actual stopping point within tolerance
        path, moves, cost, x, y = a_star_search(current_position, goal_point, grid)

        if path:
            movements.append((path, moves))  # Store the path and moves
            total_cost += cost
            current_position = path[-1]  # Use the final position in the path as the new start
            if path[-1][2] == 0:
                distances.append(goal_point[0]-x + PHOTO_DISTANCE)
            elif path[-1][2] == 90:
                distances.append(goal_point[1]-y + PHOTO_DISTANCE)
            elif path[-1][2] == 180:
                distances.append(x-goal_point[0] + PHOTO_DISTANCE)
            elif path[-1][2] == 270:
                distances.append(y-goal_point[1] + PHOTO_DISTANCE)
            
        else:
            print(f"No valid path between {current_position} and {goal_point}")

    return movements, total_cost, distances

def plot_traversal_with_obstacles_no_moves(movements, points, global_obstacles):
    plt.figure(figsize=(8, 8))

    # Plot start and end points for reference
    start = points[0]
    plt.plot(start[0], start[1], 'go', label='Start', markersize=10)  # Start point (green)

    for i, point in enumerate(points[1:], start=1):
        plt.plot(point[0], point[1], 'ro', label=f'Point {i}', markersize=10)  # Other points (red)

    # Draw obstacles as squares
    for obstacle in global_obstacles:
        obs_x, obs_y, direction = obstacle
        # Draw the obstacle as a 1x1 square
        obstacle_patch = patches.Rectangle((obs_x, obs_y), 1, 1, edgecolor='black', facecolor='gray', lw=2)
        plt.gca().add_patch(obstacle_patch)

        # Draw orientation arrow based on the obstacle's direction
        if direction == "L":
            plt.arrow(obs_x + 0.5, obs_y + 0.5, -0.5, 0, head_width=0.3, head_length=0.2, fc='blue', ec='blue')
        elif direction == "R":
            plt.arrow(obs_x + 0.5, obs_y + 0.5, 0.5, 0, head_width=0.3, head_length=0.2, fc='blue', ec='blue')
        elif direction == "U":
            plt.arrow(obs_x + 0.5, obs_y + 0.5, 0, 0.5, head_width=0.3, head_length=0.2, fc='blue', ec='blue')
        elif direction == "D":
            plt.arrow(obs_x + 0.5, obs_y + 0.5, 0, -0.5, head_width=0.3, head_length=0.2, fc='blue', ec='blue')

    # Plot the paths (without movement annotations)
    for path, moves in movements:
        x = [pos[0] for pos in path]
        y = [pos[1] for pos in path]
        angles = [pos[2] for pos in path]

        # Plot the path
        plt.plot(x, y, 'b-', label='Path')  # Blue line for the path

        # Draw arrows for direction
        dx = np.cos(np.radians(angles))
        dy = np.sin(np.radians(angles))

        plt.quiver(x, y, dx, dy, angles='xy', scale_units='xy', scale=1, color='r', label='Direction')

    # Set plot limits
    plt.xlim(0, 20)
    plt.ylim(0, 20)

    # Add legend and title
    plt.legend()
    plt.title("Traversal of Shortest Hamiltonian Path with Obstacles (No Moves)")

    # Show the plot
    plt.grid(True)
    plt.gca().set_aspect('equal', adjustable='box')
    plt.show()
    return 0


# After A* search is complete, print the movements
def print_movement_sequence(movements):
    print("Complete Movement Sequence:")
    for i, (path, moves) in enumerate(movements):
        print(f"Segment {i+1}:")
        for move in moves:
            print(f"  {move}")

def change_sequence_into_commands(movements):
    movement_sequence = []
    for i in range(len(movements)):
        for j in range(len(movements[i][1])):
            if movements[i][1][j] != None:
                movement_sequence.append(movements[i][1][j])
            else:
                movement_sequence.append("stop")

    return movement_sequence


def get_path_from_obstacles():
    obstacles = load_obstacles_from_state_file(filename="state.json")
    points = get_all_points(obstacles)
    grid = [[True for _ in range(40)] for _ in range(40)]
    mark_invalid_cells(grid, obstacles)
    distance_matrix = calculate_distance_matrix(points, grid)

    best_path, min_distance = find_shortest_hamiltonian_path(distance_matrix)
    # Check if best_path is None before proceeding
    if best_path is None:
        print("Error: No valid Hamiltonian path found.")
        return None, None
    
    movements, total_cost, distances = traverse_best_path_with_tolerance(best_path, points, grid)
    #print_movement_sequence(movements)
    #plot_traversal_with_obstacles_no_moves(movements, points, obstacles)
    movement_sequence = change_sequence_into_commands(movements)
    return movement_sequence, best_path, distances





# points = get_all_points(global_obstacles)
# # Mark invalid cells in the grid
# # Initialize a 40x40 grid (all valid cells are True initially)
# grid = [[True for _ in range(40)] for _ in range(40)]
#
# # Mark the invalid cells based on obstacles and edge margins
# mark_invalid_cells(grid, global_obstacles)
# print_grid(grid,global_obstacles)
# # Example of checking a position in the grid
# # Check if position (1.5, 1.5) is valid
#
#
# # Calculate the distance matrix between all points
# distance_matrix = calculate_distance_matrix(points, grid)
# print("Distance Matrix:", distance_matrix)
#
# # Find the shortest Hamiltonian path
# best_path, min_distance = find_shortest_hamiltonian_path(distance_matrix)
# print("Best Hamiltonian Path:", best_path)
# print("Minimum Distance:", min_distance)
# # Traverse the best path and get movements and total cost
# movements, total_cost = traverse_best_path_with_tolerance(best_path, points, grid)
#
# # Output the movement sequence to the console
# print_movement_sequence(movements)
#
# # Plot the traversal without showing the moves on the plot
# plot_traversal_with_obstacles_no_moves(movements, points, global_obstacles)