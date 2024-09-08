import pygame
import sys
import json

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
    'calculate_path': {'rect': pygame.Rect(button_start_x, button_start_y + 4 * (button_height + button_spacing_y), button_width, button_height), 'color': PURPLE, 'text': 'CALCULATE PATH', 'active': False}
}

pop_ups = {
    'o_1': {'rect': pygame.Rect(button_start_x, button_start_y + 65, 200, 20), 'text': '', 'active': False}
}

# Global Variables to record robot and obstacle position and direction
robot_start = [1, 1, 'U']  # Sets the starting position and direction of the robot [x, y, direction]
robot = robot_start
obstacles = []  # Initialize list to record all obstacle positions and directions
selected_cell = None  # Currently selected cell

def update_robot_pos():
    position = robot[:2]
    direction = robot[2]
    occupied_cells = [[position[0] + i, position[1] + j] for i in range(-1, 2) for j in range(-1, 2)]

    if direction == 'R':
        robot_direction = [position[0] + 1, position[1]]
    elif direction == 'L':
        robot_direction = [position[0] - 1, position[1]]
    elif direction == 'U':
        robot_direction = [position[0], position[1] + 1]
    elif direction == 'D':
        robot_direction = [position[0], position[1] - 1]

    return occupied_cells, robot_direction

def draw_grid():
    occupied_cells, robot_direction = update_robot_pos()

    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)

            pygame.draw.rect(screen, GRAY, rect, 1)

            for obs in obstacles:
                if [x, GRID_SIZE - 1 - y] == obs[:2]:
                    pygame.draw.rect(screen, BLACK, rect)
                    direction = obs[2]
                    if direction == 'U':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, 5))
                    elif direction == 'D':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE + (CELL_SIZE - 5), CELL_SIZE, 5))
                    elif direction == 'L':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, 5, CELL_SIZE))
                    elif direction == 'R':
                        pygame.draw.rect(screen, RED, pygame.Rect(MARGIN + x * CELL_SIZE + (CELL_SIZE - 5), MARGIN + y * CELL_SIZE, 5, CELL_SIZE))

            if [x, GRID_SIZE - 1 - y] == robot_direction:
                pygame.draw.rect(screen, ORANGE, rect)

            elif [x, GRID_SIZE - 1 - y] in [p[:2] for p in occupied_cells]:
                pygame.draw.rect(screen, BLUE, rect)

            if [x, GRID_SIZE - 1 - y] == selected_cell:
                pygame.draw.rect(screen, GREEN, rect, 3)

    # Draw x and y coordinates
    for i in range(GRID_SIZE):
        coord_text = str(i)
        text_surface = font_input_box.render(coord_text, True, BLACK)
        screen.blit(text_surface, (MARGIN + i * CELL_SIZE + CELL_SIZE // 2 - 6, MARGIN + GRID_SIZE * CELL_SIZE + 10))

        coord_text = str(GRID_SIZE - 1 - i)
        text_surface = font_input_box.render(coord_text, True, BLACK)
        screen.blit(text_surface, (MARGIN - 30, MARGIN + i * CELL_SIZE + CELL_SIZE // 2 - 10))

def select_cell(pos):
    global selected_cell
    x, y = (pos[0] - MARGIN) // CELL_SIZE, (pos[1] - MARGIN) // CELL_SIZE
    if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
        selected_cell = [x, GRID_SIZE - 1 - y]  # Selected cell
        print(f"Selected cell: {selected_cell}")  # Output the selected cell
    else:
        selected_cell = None  # If clicked outside the grid, select no cell
        print("No cell selected")  # Output no cell selected

def save_state_to_file():
    data = {
        'obstacles': obstacles,
        'robot': robot,
        'occupied_cells': update_robot_pos()[0]
    }
    with open('state.json', 'w') as f:
        json.dump(data, f)

def load_state_from_file():
    global obstacles, robot
    try:
        with open('state.json', 'r') as f:
            data = json.load(f)
            obstacles = data.get('obstacles', [])
            robot = data.get('robot', robot_start)  # Default value if robot data is missing
            occupied_cells = data.get('occupied_cells', [])
            if not occupied_cells:
                occupied_cells = [[robot[0] + i, robot[1] + j] for i in range(-1, 2) for j in range(-1, 2)]
    except FileNotFoundError:
        obstacles = []
        robot = robot_start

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
        json.dump({'obstacles': [], 'robot': robot, 'occupied_cells': []}, f)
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

def calculate_obstacle_path():
    print("Calculating")
    # obstacles = Algo.get_obstacles()
    # print(obstacles)

def main():
    global robot, obstacles, selected_cell
    clock = pygame.time.Clock()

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
