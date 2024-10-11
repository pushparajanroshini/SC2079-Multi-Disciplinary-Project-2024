from Algo_Front import load_obstacles_from_state_file, get_path_from_obstacles


obstacles = load_obstacles_from_state_file()

movements = get_path_from_obstacles(obstacles)

print(movements)
