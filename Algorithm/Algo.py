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
#radius = 2.5



grid = [[True for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]

global_obstacles = [[16, 17, "L"]]
# {"obstacles": [[16, 17], [4, 14], [14, 8], [17, 2], [1, 9]], "directions": ["L", "D", "L", "L", "D"]}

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
    根据障碍物和地图边界将格子标记为无效，边缘的无效半径为10cm，障碍物为15cm
    :param grid: 网格 (GRID_SIZE x GRID_SIZE)
    :param obstacles: 障碍物列表 [(x, y), ...]，每个障碍物占一个格子
    :param edge_margin: 边缘的无效半径
    :param obstacle_margin: 障碍物的无效半径
    """
    # 标记地图边缘的无效区域
    for i in range(GRID_SIZE):
        for j in range(GRID_SIZE):
            if i < edge_margin or i >= GRID_SIZE - edge_margin or j < edge_margin or j >= GRID_SIZE - edge_margin:
                grid[i][j] = False

    # 标记障碍物的无效区域，障碍物不是一个点而是一个占用整个格子的区域
    for obs_y, obs_x,_ in obstacles:
        # 障碍物周围一圈1.5个格子范围都应该被标记为无效
        for i in range(GRID_SIZE):
            for j in range(GRID_SIZE):
                # 计算障碍物格子边缘的距离，考虑障碍物占据整个格子
                distance = math.sqrt((i - obs_x)**2 + (j - obs_y)**2)
                if distance < (1 + obstacle_margin):  # 1个格子大小+1.5格子缓冲区
                    grid[i][j] = False

def print_grid(grid, obstacles):
    """
    以正方形格式打印网格，并使用特定符号标记障碍物、无效区域和可通行区域
    :param grid: 网格 (GRID_SIZE x GRID_SIZE)
    :param obstacles: 障碍物列表 [(x, y), ...]
    """
    for i in range(GRID_SIZE - 1, -1, -1):  # 从上到下打印网格（符合坐标系）
        row = []
        for j in range(GRID_SIZE):
            if (i, j) in obstacles:
                row.append("O")  # 障碍物用 "O" 表示
            elif not grid[i][j]:
                row.append("X")  # 无效区域用 "X" 表示
            else:
                row.append("0")  # 可通行区域用 "0" 表示
        print(" ".join(row))

def get_photo_point(obstacle_x, obstacle_y, obstacle_direction):
    """
    根据障碍物位置和朝向生成拍照点及相应的拍照角度范围
    :param obstacle_x: 障碍物的x坐标
    :param obstacle_y: 障碍物的y坐标
    :param obstacle_direction: 障碍物的朝向（0表示右，90表示上，180表示左，270表示下）
    :return: 拍照点的x, y坐标及相机朝向的可接受角度范围
    """
    if obstacle_direction == 180 or obstacle_direction == "L":  # 障碍物朝左，拍照点在左侧，拍照方向朝右
        photo_x = obstacle_x - PHOTO_DISTANCE
        photo_y = obstacle_y
        angle = 0  # 相机朝右，角度范围在 [345°, 15°]
    elif obstacle_direction == 0 or obstacle_direction == "R":  # 障碍物朝右，拍照点在右侧，拍照方向朝左
        photo_x = obstacle_x + PHOTO_DISTANCE
        photo_y = obstacle_y
        angle = 180 # 相机朝左，角度范围在 [165°, 195°]
    elif obstacle_direction == 90 or obstacle_direction == "U":  # 障碍物朝上，拍照点在上方，拍照方向朝下
        photo_x = obstacle_x
        photo_y = obstacle_y + PHOTO_DISTANCE
        angle_range = 270  # 相机朝下，角度范围在 [255°, 285°]
    elif obstacle_direction == 270 or obstacle_direction == "D":  # 障碍物朝下，拍照点在下方，拍照方向朝上
        photo_x = obstacle_x
        photo_y = obstacle_y - PHOTO_DISTANCE
        angle_range = 90  # 相机朝上，角度范围在 [75°, 105°]
    else:
        raise ValueError("Invalid obstacle direction")

    return [photo_x, photo_y, angle]


RADIUS = 25
# 单步转弯时的角度变化
STEP_ANGLE = 45  # 45度的转弯
# 预先计算的x和y的变化量
TURN_DISPLACEMENT_ANGLE = 22.5
TURN_DISPLACEMENT = 1.9135433101970804
STEP_SIZE = 1
def move_forward(x, y, theta, step=STEP_SIZE):
    """向前移动"""
    theta_rad = math.radians(theta)
    new_x = x + step * math.cos(theta_rad)
    new_y = y + step * math.sin(theta_rad)
    return new_x, new_y, theta

def move_backward(x, y, theta, step=STEP_SIZE):
    """向后移动"""
    theta_rad = math.radians(theta)
    new_x = x - step * math.cos(theta_rad)
    new_y = y - step * math.sin(theta_rad)
    return new_x, new_y, theta



def turn_left_forward(x, y, theta, step_angle=STEP_ANGLE):
    new_theta = theta + step_angle  # 向左转，角度增加
    # 依据当前朝向，调整 DELTA_X 和 DELTA_Y 的方向
    theta_rad = math.radians(theta+TURN_DISPLACEMENT_ANGLE)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_left_backward(x, y, theta, step_angle=STEP_ANGLE):
    new_theta = theta - step_angle  # 向左转，角度增加
    # 依据当前朝向，调整 DELTA_X 和 DELTA_Y 的方向
    theta_rad = math.radians(theta - TURN_DISPLACEMENT_ANGLE + 180)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_right_forward(x, y, theta, step_angle=STEP_ANGLE):
    new_theta = theta - step_angle  # 向右转，角度减少
    # 依据当前朝向，调整 DELTA_X 和 DELTA_Y 的方向
    theta_rad = math.radians(theta - TURN_DISPLACEMENT_ANGLE)
    dx = TURN_DISPLACEMENT * math.cos(theta_rad)
    dy = TURN_DISPLACEMENT * math.sin(theta_rad)
    new_x = x + dx
    new_y = y + dy
    return new_x, new_y, new_theta

def turn_right_backward(x, y, theta, step_angle=STEP_ANGLE):
    new_theta = theta + step_angle  # 向右转，角度减少
    # 依据当前朝向，调整 DELTA_X 和 DELTA_Y 的方向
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
    return 10*abs(theta1 - theta2)

def is_valid(x, y, grid):
    grid_x = int(math.floor(x))  # 向下取整
    grid_y = int(math.floor(y))
    if 1 <= grid_x < len(grid) and 1 <= grid_y < len(grid[0]):
        return grid[grid_x][grid_y] != False  # 'X'表示障碍物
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
    backtrack_path = {}  # 用于存储路径节点
    backtrack_move = {}  # 用于存储每一步的动作

    start_node = (start[0], start[1], start[2])  # (x, y, theta)
    goal_node = (goal[0], goal[1], goal[2])

    open_list.put((0, start_node))
    cost[start_node] = 0
    backtrack_path[start_node] = None
    backtrack_move[start_node] = None  # 起点没有动作

    while not open_list.empty():
        _, current_node = open_list.get()
        x, y, theta = current_node

        # 如果接近目标，则停止搜索
        if heuristic_distance(x, y, goal[0], goal[1]) < 0.5 and heuristic_angle(theta, goal[2]) < 15:
            return reconstruct_path(backtrack_path, backtrack_move, current_node)

        # 生成所有可能的动作并计算新的节点
        for action in ['forward', 'backward', 'left_forward', 'right_forward', 'left_backward', 'right_backward']:
            new_x, new_y, new_theta = move(x, y, theta, action)  # 调用你定义的移动函数
            if not is_valid(new_x, new_y, grid):
                continue  # 跳过无效区域

            new_cost = cost[current_node] + get_movement_cost(action)
            new_node = (new_x, new_y, new_theta)

            # 如果该节点未被探索过，或者找到了更优路径，则更新
            if new_node not in cost or new_cost < cost[new_node]:
                cost[new_node] = new_cost
                priority = new_cost + heuristic_distance(new_x, new_y, goal[0], goal[1]) + heuristic_angle(new_theta, goal[2])
                open_list.put((priority, new_node))  # 加入优先队列
                backtrack_path[new_node] = current_node  # 记录父节点
                backtrack_move[new_node] = action  # 记录当前节点的动作

    return None  # 如果未找到路径

# 回溯路径，同时返回路径和动作
def reconstruct_path(backtrack_path, backtrack_move, end_node):
    path = []
    moves = []
    while end_node:
        path.append(end_node)  # 保存节点
        moves.append(backtrack_move[end_node])  # 保存动作
        end_node = backtrack_path[end_node]
    path.reverse()
    moves.reverse()
    return path, moves  # 返回路径和动作

def move(x, y, theta, action):
    if action == 'forward':
        return move_forward(x, y, theta)  # 直接调用你定义的前进函数
    elif action == 'backward':
        return move_backward(x, y, theta)  # 直接调用你定义的后退函数
    elif action == 'left_forward':
        return turn_left_forward(x, y, theta)  # 调用左前转弯函数
    elif action == 'right_forward':
        return turn_right_forward(x, y, theta)  # 调用右前转弯函数
    elif action == 'left_backward':
        return turn_left_backward(x, y, theta)  # 调用左后转弯函数
    elif action == 'right_backward':
        return turn_right_backward(x, y, theta)  # 调用右后转弯函数

start = (1.5, 1.5, 90)  # 起点 (x, y, 角度)
goal = get_photo_point(global_obstacles[0][0],global_obstacles[0][1],global_obstacles[0][2])
print(goal)

grid = [['.' for _ in range(20)] for _ in range(20)]  # 假设没有障碍物的网格
mark_invalid_cells(grid, global_obstacles, edge_margin=EDGE_MARGIN, obstacle_margin=OBSTACLE_MARGIN)
print_grid(grid,global_obstacles)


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

# 绘制路径
plt.figure(figsize=(8, 8))

# 绘制起点和终点
plt.plot(x[0], y[0], 'go', label='Start', markersize=10)  # 起点为绿色
plt.plot(x[-1], y[-1], 'ro', label='End', markersize=10)  # 终点为红色

# 绘制路径线
plt.plot(x, y, 'b-', label='Path')  # 用蓝色线段连接路径点

# 使用 quiver 绘制方向箭头
dx = np.cos(np.radians(angles))  # x 方向上的变化量
dy = np.sin(np.radians(angles))  # y 方向上的变化量

# 绘制箭头表示方向
plt.quiver(x, y, dx, dy, angles='xy', scale_units='xy', scale=1, color='r', label='Direction')

# 在每个路径节点标注相应的动作
for i, (xi, yi, move) in enumerate(zip(x, y, moves)):
    plt.text(xi, yi, f'{move}', fontsize=9, ha='right', color='black')
    plt.text(xi, yi-0.5, f'({xi:.1f}, {yi:.1f})', fontsize=8, ha='center', color='blue')  # 标注坐标

# 设置图的范围
plt.xlim(0, 20)
plt.ylim(0, 20)

# 添加图例和标题
plt.legend()
plt.title("Vehicle Path with Directions and Moves")

# 显示图形
plt.grid(True)
plt.gca().set_aspect('equal', adjustable='box')
plt.show()


#x, y, theta = 0, 0, 90  # 初始位置为 (0, 0)，朝上

# # 左前转弯
# x, y, theta = turn_left_forward(x, y, theta)
# print(f"左前转弯后的位置: ({x}, {y})，角度: {theta}")
# # 右后转弯
#
# x, y, theta = turn_left_backward(x, y, theta)
# print(f"左后转弯后的位置: ({x}, {y})，角度: {theta}")
#
# x, y, theta = turn_right_backward(x, y, theta)
# print(f"右后转弯后的位置: ({x}, {y})，角度: {theta}")
#
# x, y, theta = turn_right_forward(x, y, theta)
# print(f"右前转弯后的位置: ({x}, {y})，角度: {theta}")
#


# 标记无效格子
# mark_invalid_cells(grid, global_obstacles)
# print_grid(grid,global_obstacles)
#
# obstacle_x, obstacle_y, obstacle_direction = global_obstacles[0] # 障碍物朝左
# photo_point, angle_range = get_photo_point(obstacle_x, obstacle_y, obstacle_direction)
# print(f"Photo point: {photo_point}, Angle range: {angle_range}")
#



def calculate_turning_circle(photo_point, radius, direction):
    """
    计算转弯的圆心位置
    :param photo_point: 拍照点的位置和朝向
    :param radius: 转弯半径
    :param direction: 'L' 表示左转, 'R' 表示右转
    :return: 圆心的坐标
    """
    x, y, theta = photo_point  # 获取拍照点的 x, y 坐标和朝向角度
    theta_rad = math.radians(int(theta))  # 将角度转换为弧度

    # 根据方向计算圆心位置
    if direction == 'L':
        center_x = x - radius * math.sin(theta_rad)
        center_y = y + radius * math.cos(theta_rad)
    elif direction == 'R':
        center_x = x + radius * math.sin(theta_rad)
        center_y = y - radius * math.cos(theta_rad)
    else:
        raise ValueError("方向必须是 'L' 或 'R'")

    return center_x, center_y  # 返回圆心的坐标
