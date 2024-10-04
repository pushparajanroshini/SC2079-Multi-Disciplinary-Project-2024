import time

import pygame
import sys
import json
import math
import Algo_Front

# Initialize Pygame
pygame.init()

# Constants for pygame grid
WINDOW_SIZE = (800, 650)
GRID_SIZE = 20
CELL_SIZE = 25
MARGIN = 50
CONTROL_PANEL_HEIGHT = 100

# Colors for pygame grid
WHITE = (255, 255, 255)
GRAY_L = (225, 225, 225)
GRAY = (200, 200, 200)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
ORANGE = (255, 165, 0)
PURPLE = (128, 0, 128)
YELLOW = (255, 255, 0)

# Button spacing for pygame grid
button_width = 180
button_height = 40
button_spacing_y = 20  # Vertical spacing between buttons

# Calculate the starting position of the buttons on the right side of the grid
button_start_x = GRID_SIZE * CELL_SIZE + MARGIN + 20  # The x-coordinate for the buttons' starting position
button_start_y = MARGIN  # The y-coordinate for the buttons' starting position

# Fonts for pygame grid
font = pygame.font.Font(None, 36)
font_input_box = pygame.font.Font(None, 24)
font_pop_up = pygame.font.Font(None, 18)
label_font = pygame.font.Font(None, 24)

# Set up pygame display
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption('Robot Simulator')

buttons = {
    'add': {'rect': pygame.Rect(button_start_x, button_start_y, button_width, button_height), 'color': GREEN, 'text': 'ADD', 'active': False},
    'delete': {'rect': pygame.Rect(button_start_x, button_start_y + button_height + button_spacing_y, button_width, button_height), 'color': RED, 'text': 'DELETE', 'active': False},
    'rotate': {'rect': pygame.Rect(button_start_x, button_start_y + 2 * (button_height + button_spacing_y), button_width, button_height), 'color': BLUE, 'text': 'ROTATE', 'active': False},
    'reset': {'rect': pygame.Rect(button_start_x, button_start_y + 3 * (button_height + button_spacing_y), button_width, button_height), 'color': ORANGE, 'text': 'RESET', 'active': False},
    'calculate_path': {'rect': pygame.Rect(button_start_x, button_start_y + 4 * (button_height + button_spacing_y), button_width, button_height), 'color': PURPLE, 'text': 'CALCULATE PATH', 'active': False},
    'move_forward' : {'rect': pygame.Rect(button_start_x, button_start_y + 5 * (button_height + button_spacing_y), button_width, button_height),'color': GREEN,'text': 'MOVE FORWARD','active': False}, 
    'rotate_left': {'rect': pygame.Rect(button_start_x, button_start_y + 6 * (button_height + button_spacing_y), button_width, button_height), 'color': BLUE, 'text': 'ROTATE LEFT', 'active': False},
    'rotate_right': {'rect': pygame.Rect(button_start_x, button_start_y + 7 * (button_height + button_spacing_y), button_width, button_height), 'color': BLUE, 'text': 'ROTATE RIGHT', 'active': False},
    'turn_left': {'rect': pygame.Rect(button_start_x, button_start_y + 8 * (button_height + button_spacing_y), button_width, button_height), 'color': ORANGE, 'text': 'TURN LEFT', 'active': False},
    'turn_right': {'rect': pygame.Rect(button_start_x, button_start_y + 9 * (button_height + button_spacing_y), button_width, button_height), 'color': PURPLE, 'text': 'TURN RIGHT', 'active': False}
}

pop_ups = {
    'o_1': {'rect': pygame.Rect(button_start_x, button_start_y + 65, 200, 20), 'text': '', 'active': False}
}

# Global Variables to record robot and obstacle position and direction
robot_start = [1.0, 1.0, 0]  # x, y, and angle in degrees (0 represents 'U' or upwards)
robot = robot_start
ROBOT_SIZE = 3
obstacles = []  # Initialize list to record all obstacle positions and directions
selected_cell = None  # Currently selected cell

def update_robot_pos():
    position = robot[:2]
    direction = robot[2]

    # Determine robot's current position
    robot_pos = position

    return robot_pos


def draw_grid():
    robot_pos = update_robot_pos()  # Get the robot's current position

    # Draw the grids first so that when adding obstacles and robot the grids does not overwrite the display of the robot and obstacles
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            if x < 3 and y > 16:
                pygame.draw.rect(screen, YELLOW,
                                 pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 100)
                pygame.draw.rect(screen, GREEN,
                                 pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)
            else:
                pygame.draw.rect(screen, GRAY, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)

    # Draw obstacles
    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)

            # Create a blue surface for the obstacles
            for obs in obstacles:
                if [x, GRID_SIZE - 1 - y] == obs[:2]:
                    pygame.draw.rect(screen, BLUE, rect)
                    direction = obs[2]
                    if direction == 'U':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, 5))
                    elif direction == 'D':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE + (CELL_SIZE - 5), CELL_SIZE, 5))
                    elif direction == 'L':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, 5, CELL_SIZE))
                    elif direction == 'R':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE + (CELL_SIZE - 5), MARGIN + y * CELL_SIZE, 5, CELL_SIZE))

            # Draw selected cell border in green
            if [x, GRID_SIZE - 1 - y] == selected_cell:
                pygame.draw.rect(screen, GREEN, rect, 3)

    # Draw the robot
    plot_path_on_grid(screen, load_movements_from_file(), CELL_SIZE, MARGIN, GRID_SIZE)
    draw_robot(robot_pos)


def draw_robot(robot_pos):
    # Create a black surface for the robot
    robot_x = MARGIN + (robot_pos[0] - 1) * CELL_SIZE
    robot_y = MARGIN + (GRID_SIZE - 1 - robot_pos[1] - 1) * CELL_SIZE
    robot_rect = pygame.Rect(robot_x, robot_y, CELL_SIZE * ROBOT_SIZE, CELL_SIZE * ROBOT_SIZE)
    robot_surface = pygame.Surface((CELL_SIZE * ROBOT_SIZE, CELL_SIZE * ROBOT_SIZE), pygame.SRCALPHA)
    robot_surface.fill(BLACK)

    # Rotate the surface according to the robot's angle
    rotated_robot_surface = pygame.transform.rotate(robot_surface, -robot[2])
    rotated_rect = rotated_robot_surface.get_rect(center=robot_rect.center)

    # Draw the rotated robot
    screen.blit(rotated_robot_surface, rotated_rect.topleft)

    # Draw the yellow rectangle (camera) in front of the robot
    camera_width, camera_height = CELL_SIZE, CELL_SIZE // 3
    camera_surface = pygame.Surface((camera_width, camera_height), pygame.SRCALPHA)
    camera_surface.fill(YELLOW)

    # Convert robot's rotation angle to radians
    angle_rad = math.radians(robot[2])

    # Adjust camera position based on angle of robot
    camera_x = robot_rect.centerx + math.sin(angle_rad) * (5 * CELL_SIZE // 6)
    camera_y = robot_rect.centery - math.cos(angle_rad) * (5 * CELL_SIZE // 6)
    camera_pos = [camera_x, camera_y]

    # Rotate and draw the camera rectangle
    camera_surface = pygame.transform.rotate(camera_surface, -robot[2])
    rotated_camera_rect = camera_surface.get_rect(center=camera_pos)
    screen.blit(camera_surface, rotated_camera_rect.topleft)

def rotate_robot_left():
    global robot
    rotation_angle = 15 #degree to which robot will rotate
    robot[2] = (robot[2] - rotation_angle) % 360  # Rotate robot's angle by rotation_angle degrees, wrap around at 0
    print(f"Robot rotated left to {robot[2]} degrees")
    save_state_to_file()  # Save the robot's updated state

def rotate_robot_right():
    global robot
    rotation_angle = 15 #degree to which robot will rotate
    robot[2] = (robot[2] + rotation_angle) % 360  # Rotate robot's angle by rotation_angle degrees, wrap around at 360
    print(f"Robot rotated right to {robot[2]} degrees")
    save_state_to_file()  # Save the robot's updated state


def move_robot_forward():
    step = 0.1
    num_steps = 10
    for _ in range(num_steps):
        angle_rad = math.radians(robot[2])
        robot[0] = robot[0] + math.sin(angle_rad) * step
        robot[1] = robot[1] + math.cos(angle_rad) * step
        screen.fill(WHITE)
        draw_grid()
        draw_control_panel()
        pygame.display.flip()
        pygame.time.delay(30)

    print(f"Robot moved to: ({robot[0]}, {robot[1]})")
    save_state_to_file()  # Save the robot's updated state

def move_robot_backward():
    step = -0.1
    num_steps = 10
    for _ in range(num_steps):
        angle_rad = math.radians(robot[2])
        robot[0] = robot[0] + math.sin(angle_rad) * step
        robot[1] = robot[1] + math.cos(angle_rad) * step
        screen.fill(WHITE)
        draw_grid()
        draw_control_panel()
        pygame.display.flip()
        pygame.time.delay(30)

    print(f"Robot moved to: ({robot[0]}, {robot[1]})")
    save_state_to_file()  # Save the robot's updated state


def turn_robot_arc(direction):
    step = 0.044  # The distance to move forward each step
    arc_angle = 1  # The angle to turn at each step
    num_steps = 15  # Total steps for a smooth arc

    for _ in range(num_steps):
        if direction == 'left':
            robot[2] = (robot[2] - arc_angle) % 360  # Adjust to turn left
        elif direction == 'right':
            robot[2] = (robot[2] + arc_angle) % 360  # Adjust to turn right

        # Move the robot forward slightly
        angle_rad = math.radians(robot[2])
        robot[0] += math.sin(angle_rad) * step
        robot[1] += math.cos(angle_rad) * step

        # Draw the updated robot position
        screen.fill(WHITE)
        draw_grid()
        draw_control_panel()
        pygame.display.flip()
        pygame.time.delay(30)  # Add a small delay to visualize the arc
    print(f"Robot moved to: ({robot[0]}, {robot[1]})")
    save_state_to_file()  # Save the robot's updated state

def turn_robot_arc_back(direction):
    step = -0.044  # The distance to move forward each step
    arc_angle = 1  # The angle to turn at each step
    num_steps = 15  # Total steps for a smooth arc

    for _ in range(num_steps):
        if direction == 'left':
            robot[2] = (robot[2] - arc_angle) % 360  # Adjust to turn left
        elif direction == 'right':
            robot[2] = (robot[2] + arc_angle) % 360  # Adjust to turn right

        # Move the robot forward slightly
        angle_rad = math.radians(robot[2])
        robot[0] += math.sin(angle_rad) * step
        robot[1] += math.cos(angle_rad) * step

        # Draw the updated robot position
        screen.fill(WHITE)
        draw_grid()
        draw_control_panel()
        pygame.display.flip()
        pygame.time.delay(30)  # Add a small delay to visualize the arc

    save_state_to_file()  # Save the robot's updated state

def select_cell(pos):
    global selected_cell
    x, y = (pos[0] - MARGIN) // CELL_SIZE, (pos[1] - MARGIN) // CELL_SIZE
    if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
        selected_cell = [x, GRID_SIZE - 1 - y]  # Selected cell
        print(f"Selected cell: {selected_cell}")  # Output the selected cell
    else:
        selected_cell = None  # If clicked outside the grid, select no cell
        print("No cell selected")  # Output no cell selected




def add_obstacle():
    global obstacles
    if selected_cell and not any(obs[:2] == selected_cell for obs in obstacles):
        obstacles.append([selected_cell[0], selected_cell[1], 'U'])
        print(f"Obstacle added at {selected_cell}")
        save_state_to_file()

def delete_obstacle():
    global obstacles
    if selected_cell:
        obstacles = [obs for obs in obstacles if obs[:2] != selected_cell]
        save_state_to_file()

def rotate_obstacle():
    global obstacles
    if selected_cell:
        for obs in obstacles:
            if obs[:2] == selected_cell:
                direction = obs[2]
                if direction == 'U':
                    obs[2] = 'R'
                elif direction == 'R':
                    obs[2] = 'D'
                elif direction == 'D':
                    obs[2] = 'L'
                elif direction == 'L':
                    obs[2] = 'U'
                save_state_to_file()  # Save updated direction
                print(f"Direction updated to {obs[2]} at position {selected_cell}")
                return
        print("No obstacle selected for rotation")

def reset_board():
    global obstacles, robot, selected_cell
    obstacles = []
    robot = robot_start  # Reset robot position and direction
    selected_cell = None
    pop_ups['o_1']['text'] = "Board reset"
    print("Board has been reset")

    # Clear the JSON file contents
    with open('state.json', 'w') as f:
        json.dump({'obstacles': [], 'robot': robot}, f)
    with open("movements.json",'w') as f:
        json.dump({"movements":[]}, f)
    print("state.json has been cleared")

def draw_buttons():
    for key, box in buttons.items():
        pygame.draw.rect(screen, box['color'], box['rect'])
        pygame.draw.rect(screen, BLACK, box['rect'], 2)
        text_surface = font_input_box.render(box['text'], True, BLACK)
        text_rect = text_surface.get_rect(center=box['rect'].center)
        screen.blit(text_surface, text_rect)

def draw_pop_ups():
    for key, box in pop_ups.items():
        pygame.draw.rect(screen, WHITE, box['rect'])
        text_surface = font_pop_up.render(box['text'], True, BLACK)
        screen.blit(text_surface, (box['rect'].x + 6, box['rect'].y + 8))

def draw_control_panel():
    # Draw background
    panel_rect = pygame.Rect(0, GRID_SIZE * CELL_SIZE + MARGIN + 50, WINDOW_SIZE[0], CONTROL_PANEL_HEIGHT)
    pygame.draw.rect(screen, WHITE, panel_rect)

    # Draw buttons
    draw_buttons()
    draw_pop_ups()


import pygame


def draw_arrow(screen, start, end, color=(0, 255, 0), arrow_size=10):
    """Draws an arrow from start to end on the pygame screen."""
    pygame.draw.line(screen, color, start, end, 3)  # Draw the main line

    # Calculate direction of the arrow
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    angle = math.atan2(dy, dx)

    # Calculate arrowhead points
    arrow_end_1 = (end[0] - arrow_size * math.cos(angle - math.pi / 6),
                   end[1] - arrow_size * math.sin(angle - math.pi / 6))
    arrow_end_2 = (end[0] - arrow_size * math.cos(angle + math.pi / 6),
                   end[1] - arrow_size * math.sin(angle + math.pi / 6))

    # Draw arrowhead as a triangle
    pygame.draw.polygon(screen, color, [end, arrow_end_1, arrow_end_2])


def plot_path_on_grid(screen, movements, CELL_SIZE, MARGIN, GRID_SIZE):
    """Plots the path with arrows on the pygame grid."""
    for i, (path, _) in enumerate(movements):
        prev_pos = None

        for point in path:
            x, y = point[0], point[1]

            # Convert grid positions to screen positions
            screen_x = MARGIN + x * CELL_SIZE
            screen_y = MARGIN + (GRID_SIZE - 1 - y) * CELL_SIZE  # Inverted y-axis for pygame

            if prev_pos:
                # Draw a line from previous point to the current point
                prev_screen_x, prev_screen_y = prev_pos
                draw_arrow(screen, (prev_screen_x, prev_screen_y), (screen_x, screen_y))

            # Update previous position
            prev_pos = (screen_x, screen_y)


def calculate_obstacle_path():
    print("Calculating")
    global_obstacles = Algo_Front.load_obstacles_from_state_file()
    points = Algo_Front.get_all_points(global_obstacles)
    grid = [[True for _ in range(40)] for _ in range(40)]
    Algo_Front.mark_invalid_cells(grid, global_obstacles)
    distance_matrix = Algo_Front.calculate_distance_matrix(points, grid)

    best_path, min_distance = Algo_Front.find_shortest_hamiltonian_path(distance_matrix)
    # Traverse the best path and get movements and total cost
    movements, total_cost = Algo_Front.traverse_best_path_with_tolerance(best_path, points, grid)
    save_movements_to_file(movements)
    # Output the movement sequence to the console
    Algo_Front.print_movement_sequence(movements)
    time.sleep(1)
    for i, (path, moves) in enumerate(movements):
        print(f"Segment {i + 1}:")
        for move in moves:
            print(f"  {move}")
            if move == None:
                continue
            elif move == 'forward':
                move_robot_forward()
            elif move == 'backward':
                move_robot_backward()
            elif move == 'left_forward':
                for j in range(3):
                    turn_robot_arc('left')
            elif move == 'right_forward':
                for j in range(3):
                    turn_robot_arc('right')
            elif move == 'right_backward':
                for j in range(3):
                    turn_robot_arc_back('left')
            elif move == 'left_backward':
                for j in range(3):
                    turn_robot_arc_back('right')
        time.sleep(1)
    return 0




def save_state_to_file():
    data = {
        'obstacles': obstacles,
        'robot': robot
    }
    with open('state.json', 'w') as f:
        json.dump(data, f)

def save_movements_to_file(movements):
    data = {
        'movements': movements,
    }
    with open('movements.json', 'w') as f:
        json.dump(data, f)

def load_state_from_file():
    global obstacles, robot
    try:
        with open('state.json', 'r') as f:
            data = json.load(f)
            obstacles = data.get('obstacles', [])
            robot = data.get('robot', robot_start)  # Default value if robot data is missing

            # Ensure robot[2] (angle) is a float
            if isinstance(robot[2], str):
                robot[2] = float(robot[2])

    except FileNotFoundError:
        obstacles = []
        robot = robot_start

def load_movements_from_file():

    try:
        with open('movements.json', 'r') as f:
            data = json.load(f)
            movements = data.get('movements', []) # Default value if robot data is missing

            # Ensure robot[2] (angle) is a float
            if isinstance(robot[2], str):
                robot[2] = float(robot[2])

    except FileNotFoundError:
        movements = []
    return movements

def main():
    global robot, obstacles, selected_cell
    clock = pygame.time.Clock()
    # reset_board()

    load_state_from_file()  # Load state (obstacles and robot) when starting

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                reset_board()  # Reset the board when quitting
                pygame.quit()
                sys.exit()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                button_clicked = False
                for key, box in buttons.items():
                    if box['rect'].collidepoint(event.pos):
                        button_clicked = True
                        if key == 'add':
                            add_obstacle()
                        elif key == 'delete':
                            delete_obstacle()
                        elif key == 'rotate':
                            rotate_obstacle()
                        elif key == 'reset':
                            reset_board()
                        elif key == 'calculate_path':
                            calculate_obstacle_path()
                        elif key == 'move_forward':
                            move_robot_forward()
                        elif key == 'rotate_left':
                            rotate_robot_left()
                        elif key == 'rotate_right':
                            rotate_robot_right()
                        elif key == 'turn_left':
                            turn_robot_arc('left')
                        elif key == 'turn_right':
                            turn_robot_arc('right')

                if not button_clicked:
                    select_cell(event.pos)

        screen.fill(WHITE)  # Clear the screen

        draw_grid()  # Draw grid and obstacles
        draw_control_panel()  # Draw control panel or other UI elements
        draw_buttons()  # Draw buttons last to ensure they're not covered

        pygame.display.flip()
        clock.tick(30)

if __name__ == "__main__":
    main()
