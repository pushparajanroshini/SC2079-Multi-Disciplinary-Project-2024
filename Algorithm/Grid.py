import pygame
import sys
import json

# Initialize Pygame
pygame.init()

# Constants
WINDOW_SIZE = (800, 650)
GRID_SIZE = 20
CELL_SIZE = 25
MARGIN = 50
CONTROL_PANEL_HEIGHT = 100

START_POS = [1, 1]
START_DIRECTION = 'U'
OBSTACLES = []
OBSTACLE_DIRECTIONS = []

# Colors
WHITE = (255, 255, 255)
GRAY_L = (225, 225, 225)
GRAY = (200, 200, 200)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
ORANGE = (255, 165, 0)

# Set up display
screen = pygame.display.set_mode(WINDOW_SIZE)
pygame.display.set_caption('Robot Simulator')

# Fonts
font = pygame.font.Font(None, 36)
font_input_box = pygame.font.Font(None, 24)
font_pop_up = pygame.font.Font(None, 18)
label_font = pygame.font.Font(None, 24)

# Input fields
input_boxes = {
    'x_o': {'rect': pygame.Rect(GRID_SIZE * CELL_SIZE + MARGIN + 20, MARGIN + 45, 80, 30), 'text': '0',
            'active': False},
    'y_o': {'rect': pygame.Rect(GRID_SIZE * CELL_SIZE + MARGIN + 105, MARGIN + 45, 80, 30), 'text': '0',
            'active': False},
    'direction_o': {'rect': pygame.Rect(GRID_SIZE * CELL_SIZE + MARGIN + 190, MARGIN + 45, 30, 30), 'text': 'U',
                    'active': False}
}

button_width = 150
button_height = 40
button_spacing_y = 20  # 按钮之间的纵向间距

# 计算按钮在棋盘右侧的起始位置
start_x = GRID_SIZE * CELL_SIZE + MARGIN + 20
start_y = MARGIN  # 按钮的起始 y 坐标

buttons = {
    'add': {'rect': pygame.Rect(start_x, start_y, button_width, button_height), 'color': GREEN,
            'text': 'ADD', 'active': False},
    'delete': {'rect': pygame.Rect(start_x, start_y + button_height + button_spacing_y, button_width, button_height), 'color': RED,
               'text': 'DELETE', 'active': False},
    'rotate': {'rect': pygame.Rect(start_x, start_y + 2 * (button_height + button_spacing_y), button_width, button_height), 'color': BLUE,
               'text': 'ROTATE', 'active': False},
    'reset': {'rect': pygame.Rect(start_x, start_y + 3 * (button_height + button_spacing_y), button_width, button_height), 'color': ORANGE,
              'text': 'RESET', 'active': False}
}


pop_ups = {
    'o_1': {'rect': pygame.Rect(GRID_SIZE * CELL_SIZE + MARGIN + 20, MARGIN + 110, 200, 20), 'text': '',
            'active': False}
}

# Global variables
start_pos = START_POS
start_direction = START_DIRECTION
obstacles = OBSTACLES
obstacle_directions = OBSTACLE_DIRECTIONS
selected_cell = None  # 当前选中的格子


# Functions
def update_robot_pos(p, d):
    robot_position = []
    robot_position.extend([[p[0] + i, p[1] + j] for i in range(-1, 2) for j in range(-1, 2)])

    if d == 'R':
        robot_head = robot_position.pop(7)
    elif d == 'L':
        robot_head = robot_position.pop(1)
    elif d == 'D':
        robot_head = robot_position.pop(3)
    elif d == 'U':
        robot_head = robot_position.pop(5)

    return robot_position, robot_head


def draw_grid():
    robot_pos, robot_head = update_robot_pos(start_pos, start_direction)

    for x in range(GRID_SIZE):
        for y in range(GRID_SIZE):
            rect = pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, CELL_SIZE)

            pygame.draw.rect(screen, GRAY, rect, 1)

            if [x, GRID_SIZE - 1 - y] in obstacles:
                pygame.draw.rect(screen, BLACK, rect)
                i = obstacles.index([x, GRID_SIZE - 1 - y])
                direction = obstacle_directions[i]
                if direction == 'U':
                    pygame.draw.rect(screen, RED,
                                     pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, CELL_SIZE, 5))
                elif direction == 'D':
                    pygame.draw.rect(screen, RED,
                                     pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE + (CELL_SIZE - 5),
                                                 CELL_SIZE, 5))
                elif direction == 'L':
                    pygame.draw.rect(screen, RED,
                                     pygame.Rect(MARGIN + x * CELL_SIZE, MARGIN + y * CELL_SIZE, 5, CELL_SIZE))
                elif direction == 'R':
                    pygame.draw.rect(screen, RED,
                                     pygame.Rect(MARGIN + x * CELL_SIZE + (CELL_SIZE - 5), MARGIN + y * CELL_SIZE, 5,
                                                 CELL_SIZE))

            if [x, GRID_SIZE - 1 - y] == robot_head:
                pygame.draw.rect(screen, ORANGE, rect)

            elif [x, GRID_SIZE - 1 - y] in robot_pos:
                pygame.draw.rect(screen, BLUE, rect)

            if [x, GRID_SIZE - 1 - y] == selected_cell:
                pygame.draw.rect(screen, GREEN, rect, 3)

    # 绘制左侧和底部的坐标轴
    for i in range(GRID_SIZE):
        # 绘制底部坐标轴
        coord_text = str(i)
        text_surface = font_input_box.render(coord_text, True, BLACK)
        screen.blit(text_surface, (MARGIN + i * CELL_SIZE + CELL_SIZE // 2 - 6, MARGIN + GRID_SIZE * CELL_SIZE + 10))

        # 绘制左侧坐标轴
        coord_text = str(GRID_SIZE - 1 - i)
        text_surface = font_input_box.render(coord_text, True, BLACK)
        screen.blit(text_surface, (MARGIN - 30, MARGIN + i * CELL_SIZE + CELL_SIZE // 2 - 10))

def select_cell(pos):
    global selected_cell
    x, y = (pos[0] - MARGIN) // CELL_SIZE, (pos[1] - MARGIN) // CELL_SIZE
    if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
        selected_cell = [x, GRID_SIZE - 1 - y]  # 选中格子
    else:
        selected_cell = None  # 如果点击在格子外，不选中任何格子


def save_obstacles_to_file():
    data = {
        'obstacles': obstacles,
        'directions': obstacle_directions
    }
    with open('obstacles.json', 'w') as f:
        json.dump(data, f)

def add_obstacle():
    global obstacles, obstacle_directions
    if selected_cell and selected_cell not in obstacles:
        obstacles.append(selected_cell[:])
        obstacle_directions.append('U')
        print(f"Obstacle added at {selected_cell}")
        save_obstacles_to_file()



def delete_obstacle():
    if selected_cell and selected_cell in obstacles:
        i = obstacles.index(selected_cell)
        obstacles.pop(i)
        obstacle_directions.pop(i)
        save_obstacles_to_file()

def rotate_obstacle():
    if selected_cell and selected_cell in obstacles:
        i = obstacles.index(selected_cell)
        direction = obstacle_directions[i]
        if direction == 'U':
            obstacle_directions[i] = 'R'
        elif direction == 'R':
            obstacle_directions[i] = 'D'
        elif direction == 'D':
            obstacle_directions[i] = 'L'
        elif direction == 'L':
            obstacle_directions[i] = 'U'
        save_obstacles_to_file()  # 保存更新后的方向
        print(f"方向更新为 {obstacle_directions[i]} at position {selected_cell}")
    else:
        print("没有选中的障碍物进行旋转")


def reset_board():
    global obstacles, obstacle_directions, selected_cell
    obstacles = []
    obstacle_directions = []
    selected_cell = None
    pop_ups['o_1']['text'] = "Board reset"
    print("Board has been reset")

def draw_buttons():
    for key, box in buttons.items():
        pygame.draw.rect(screen, box['color'], box['rect'])
        pygame.draw.rect(screen, BLACK, box['rect'], 2)
        # 将文本居中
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

def select_cell(pos):
    global selected_cell
    x, y = (pos[0] - MARGIN) // CELL_SIZE, (pos[1] - MARGIN) // CELL_SIZE
    if 0 <= x < GRID_SIZE and 0 <= y < GRID_SIZE:
        selected_cell = [x, GRID_SIZE - 1 - y]  # 选中格子
        print(f"Selected cell: {selected_cell}")  # 输出选中的格子
    else:
        selected_cell = None  # 如果点击在格子外，不选中任何格子
        print("No cell selected")  # 输出没有选中格子

def rotate_obstacle():
    if selected_cell and selected_cell in obstacles:
        i = obstacles.index(selected_cell)
        direction = obstacle_directions[i]
        if direction == 'U':
            obstacle_directions[i] = 'R'
        elif direction == 'R':
            obstacle_directions[i] = 'D'
        elif direction == 'D':
            obstacle_directions[i] = 'L'
        elif direction == 'L':
            obstacle_directions[i] = 'U'

def main():
    global start_pos, start_direction, obstacles, obstacle_directions, robot_pos, robot_head, selected_cell
    clock = pygame.time.Clock()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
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

                if not button_clicked:
                    select_cell(event.pos)

        save_obstacles_to_file()

        screen.fill(WHITE)  # 首先清空屏幕

        draw_grid()          # 绘制棋盘及障碍物
        draw_control_panel() # 绘制控制面板或其他UI元素
        draw_buttons()       # 最后绘制按钮，确保不被覆盖

        pygame.display.flip()
        clock.tick(30)

if __name__ == "__main__":
    main()



