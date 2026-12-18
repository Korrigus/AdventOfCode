from pathlib import Path
import aaw_utils
import math
import collections

# Start by just doing the T grid with the mundane grids, so we get the caching working
# 2 Concepts for things we want to "Cache" on a mundane grid:
#   - The cost to get from one door of a room to the other door, keyed like ('L', 'T', 'R') (left door of room 'T' to the right door)
#   - Which "room seams" are valid passthroughs or not, keyed like ('U', 'T', 'R', 't') (moving from the TOP entrance of 'T', RIGHT, to 't' is VALID or NOT VALID movement)
# Each of these gets calculated ONCE, then we can just look up the values whenever these rooms come up in this arrangement again


# Misc types for clarity and safety
# e.g. (0, 1)
type coords_type = tuple[int,int]
# e.g. (0, 1, "L_36")
type recursive_coords_type = tuple[int,int,str]

class PathfindingNode():
    def __init__(self, coords: coords_type, cost_from_start: int, distance_to_goal: int):
        self.coords = coords
        self.total_cost_from_start = cost_from_start
        self.distance_to_goal = distance_to_goal
        self.total_distance_to_goal = cost_from_start + distance_to_goal
        # self.fn = self.total_distance_to_goal
        # self.gn = self.total_cost_from_start
        # self.hn = self.distance_to_goal

class RecursivePathfindingNode():
    def __init__(self, coords: tuple[int,int,str], cost_from_start: int, distance_to_goal: int, parent_room: str):
        self.coords = coords
        self.total_cost_from_start = cost_from_start
        self.distance_to_goal = distance_to_goal
        self.total_distance_to_goal = cost_from_start + distance_to_goal

        self.parent_room = parent_room
        # self.fn = self.total_distance_to_goal
        # self.gn = self.total_cost_from_start
        # self.hn = self.distance_to_goal

    def get_other_side_of_door(self, room: Room) -> RecursivePathfindingNode:
        corresponding_door = get_correspoding_next_room_door(self.coords[2])
        match self.coords[2][0]:
            case 'U':
                new_coords = (self.coords[0]-1, self.coords[1], corresponding_door)
            case 'D':
                new_coords = (self.coords[0]+1, self.coords[1], corresponding_door)
            case 'L':
                new_coords = (self.coords[0], self.coords[1]-1, corresponding_door)
            case 'R':
                new_coords = (self.coords[0], self.coords[1]+1, corresponding_door)
            case _:
                raise ValueError('Unexpected door string')
        return RecursivePathfindingNode(coords=new_coords, cost_from_start=self.total_cost_from_start + 1, distance_to_goal=0, parent_room=self.parent_room)

class Room():
    def __init__(self, label: str, recursive_grid: list[list[str]], mundane_grid: list[list[str]]):
        self.label = label
        self.recursive_grid = recursive_grid
        self.mundane_grid = mundane_grid

        self.num_rows = len(self.recursive_grid)
        self.num_cols = len(self.recursive_grid[0])

        if self.num_rows != len(mundane_grid) or self.num_cols != len(mundane_grid[0]):
            raise ValueError('Mundane and Recursive grids do not have the same dimensions!')

        # Store this rooms path information PER RECURSION LEVEL
        # OUTER Key/Value pair is Recursion Level → below
        # INNER Key/Value pair is Door Pair → Path Length (e.g "{R_12,U_16} → 4")
        self.valid_paths_at_recursion_level: dict[int, dict[frozenset[str], int]] = dict()

    def neighbors_of_coords(self, coords: coords_type) -> dict[str, Room]:
        neighbors: dict[str, Room] = {}
        if coords[0]-1 >= 0:
            neighbors['U'] = room_dict[self.recursive_grid[coords[0]-1][coords[1]]]
        if coords[0]+1 < self.num_rows:
            neighbors['D'] = room_dict[self.recursive_grid[coords[0]+1][coords[1]]]
        if coords[1]-1 >= 0:
            neighbors['L'] = room_dict[self.recursive_grid[coords[0]][coords[1]-1]]
        if coords[1]+1 < self.num_cols:
            neighbors['R'] = room_dict[self.recursive_grid[coords[0]][coords[1]+1]]
        return neighbors

# Given a recursion level, allows looking up the coordinates of the outer doors of that recursion level in the
# previous recursion-level's coordinates (for pathfinding)
# e.g. door_coords = DoorLookupCache(2) # 25 doors per outer edge
#      door_coords['L_6'] → (1, 0, 'L_1') # The 7th door down on the left edge is the 2nd door down on the left side of the sub-room at row=1,col=0
class DoorLookupCache:
    def __init__(self, recursion_level: int):
        self.last_grid_idx = grid_size - 1
        self.num_doors_per_cell = int(math.pow(grid_size, recursion_level - 1))

    def __getitem__(self, key: str) -> recursive_coords_type:
        # keys of format "<door side>_<door num (from 0)>" "L_123", "U_2", "D_0", etc.
        door_side = key[0]
        door_idx = int(key[2:])
        # e.g. If 5 doors per cell, 12→2,3 | 16→3,2
        grid_idx_of_subroom, door_idx_in_subroom = divmod(door_idx, self.num_doors_per_cell)
        door_label_within_subroom = f"{door_side}_{door_idx_in_subroom}"
        if door_side == "U":
            return (0, grid_idx_of_subroom, door_label_within_subroom)
        elif door_side == "D":
            return (self.last_grid_idx, grid_idx_of_subroom, door_label_within_subroom)
        elif door_side == "L":
            return (grid_idx_of_subroom, 0, door_label_within_subroom)
        return (grid_idx_of_subroom, self.last_grid_idx, door_label_within_subroom)

class GoalLookupCache:
    def __init__(self, recursion_level: int, excluded_doors: set[str]):
        self.last_grid_idx = grid_size - 1
        self.num_doors_per_side = int(math.pow(grid_size, recursion_level))
        self.num_doors_per_cell = self.num_doors_per_side // grid_size
        self.excluded_doors = excluded_doors
        self.total_possible_goals = (4 * self.num_doors_per_side) - len(excluded_doors)

    def _coord_to_door_label(self, coord: recursive_coords_type) -> str | None:
        row, col, door_label = coord
        door_side, door_idx = door_label[0], int(door_label[2:])
        # Verify the coordinate actually lies on the outer edges of the grid (all goals are on the outer edges)
        if door_side == "U" and row == 0:
            grid_coord = col
        elif door_side == "D" and row == self.last_grid_idx:
            grid_coord = col
        elif door_side == "L" and col == 0:
            grid_coord = row
        elif door_side == "R" and col == self.last_grid_idx:
            grid_coord = row
        else:
            return None

        # "2nd top door in the 3rd room over" with 5 doors per room == 12th door
        next_level_door_idx = (grid_coord * self.num_doors_per_cell) + door_idx
        if not (0 <= next_level_door_idx < self.num_doors_per_side) or not (0 <= door_idx < self.num_doors_per_cell):
            raise ValueError("Unexpected mismatch calculating Goal coordinates of door")
            return None
        
        door = f"{door_side}_{next_level_door_idx}"
        return None if door in self.excluded_doors else door

    def __contains__(self, coord: recursive_coords_type) -> bool:
        return self._coord_to_door_label(coord) is not None

    def __getitem__(self, coord: recursive_coords_type) -> str | None:
        return self._coord_to_door_label(coord)
    
    def get(self, coord: recursive_coords_type) -> str | None:
        return self._coord_to_door_label(coord)
            
num_pathfinding_runs = 0
num_processed_nodes = 0
ALL_DIRECTIONS_SET: set[str] = {'U', 'D', 'L', 'R'}
def calculate_pathfinding_for_recursion_level(recursion_level: int):
    global num_pathfinding_runs, num_processed_nodes
    num_pathfinding_runs = 0
    num_processed_nodes = 0

    num_doors_per_side = int(math.pow(grid_size, recursion_level))
    for room in room_dict.values():
        room.valid_paths_at_recursion_level[recursion_level] = {}
        if recursion_level == 0:
            for entrance in ALL_DIRECTIONS_SET:
                # Calculate and cache the shortest paths from this door to all other doors in this room
                mundane_pathfinding(room, entrance + "_0")
        else:
            # TODO RECURSIVELY do pathfinding rather than calculating it for every room, since some will NEVER be pathed through?
            # Instead of iteration through ALL POSSIBLE doors, just LOOK UP the valid doors on the edge of each room based on the 
            # sub-rooms in the recursive grid, and the possible paths through that sub-rom
            #   Previous R=1 stats: 80 PF runs, 368 processed nodes
            #   Previous R=2 stats: 400 PF runs, 636 processed nodes
            #   New      R=1 stats: 24  PF runs, 214 processed nodes
            #   Next     R=2 stats: 24  PF runs, 162 processed nodes
            #   Next     R=3 stats: 24  PF runs, 162 processed nodes
            #   Next     R=4 stats: 24  PF runs, 162 processed nodes
            starting_doors = set[str]()
            # NICE
            for i in range(grid_size):
                # TODO Left edge of the grid
                left_room = room_dict[room.recursive_grid[i][0]]
                right_room = room_dict[room.recursive_grid[i][grid_size-1]]
                top_room = room_dict[room.recursive_grid[0][i]]
                bottom_room = room_dict[room.recursive_grid[grid_size-1][i]]
                for door_label, sub_room in (('L', left_room), ('R', right_room), ('U', top_room), ('D', bottom_room)):
                    valid_paths = sub_room.valid_paths_at_recursion_level[recursion_level-1]
                    # print(f'\tPATHS THROUGH "{sub_room.label}": {valid_paths}')
                    for door_pair in valid_paths:
                        for door in door_pair:
                            if door[0] == door_label:
                                label, idx = door.split('_')
                                start_door = f"{label}_{int(idx) + (i * int(math.pow(grid_size, recursion_level - 1)))}"
                                starting_doors.add(start_door)
                        # if any(door[0] == door_label for door in door_pair):
                        #     a, b = door_pair
                        #     door = a if a[0] == door_label else b
                        #     label, idx = door.split('_')
                        #     start_door = label + '_' + str(int(idx) + (i * int(math.pow(grid_size, recursion_level-1))))
                        #     # print(f'\t\tADDING {start_door} TO SET DUE TO PATH: {sub_room.label} - {set(door_pair)}: {valid_paths[door_pair]}')
                        #     starting_doors.add(start_door)
                # TODO Right edge of the grid
                # TODO Top edge of the grid
                # TODO Bottom edge of the grid
            # print(f'\tUSING STARTING DOORS FOR ROOM "{room.label}": {starting_doors}')
            for door in starting_doors:
                # print(f'\t\tSTARTING DOOR: {door}')
                recursive_pathfinding(recursion_level, room, door)
            # for door_num in range(num_doors_per_side):
            #     recursive_pathfinding(recursion_level, room, entrance + "_" + str(door_num))

    num_rooms = len(room_dict)
    num_doors_per_room = num_doors_per_side * 4
    possible_paths_per_room = (num_doors_per_room * (num_doors_per_room-1)) // 2
    print(f'\t\tPreprocessed {len(room_dict)} Rooms at recursion level {recursion_level}!')
    print(f'\t\t\tFound {sum(len(room.valid_paths_at_recursion_level[recursion_level]) for room in room_dict.values())} valid paths out of {num_rooms * possible_paths_per_room}!')
    print(f'\t\t\tTOTAL PATHFINDING RUNS: {num_pathfinding_runs}')
    print(f'\t\t\tTOTAL PROCESSED NODES:  {num_processed_nodes}')

NEIGHBOR_DIRECTIONS: tuple[tuple[int, int], ...] = (
    (-1,  0),
    ( 1,  0),
    ( 0, -1),
    ( 0,  1),
)
# TODO Make this general to a recursion level, assuming previous level is fully calculated? OR Split into mundane vs recursive?
# Use Dijkstra's pathfinding to find the shortest distance from one door to ALL OTHER doors for the input room
# For each valid path between door-pairs found, caches it in the input room's data
def mundane_pathfinding(room: Room, starting_door: str) -> None:
    global num_pathfinding_runs, num_processed_nodes
    middle_row = grid_size // 2
    middle_col = grid_size // 2

    # Calculate the coordinates of all doors in the room
    door_coords: dict[str, coords_type] = {
        'U_0': (0,           middle_col),
        'D_0': (grid_size-1, middle_col),
        'L_0': (middle_row,  0),
        'R_0': (middle_row,  grid_size-1)
    }
    # Doors that have already had the reverse path calculated should not be used as goals
    door_pair_path_cache = room.valid_paths_at_recursion_level[0]
    already_pathed_doors = set[str]()
    for door_pair in door_pair_path_cache:
        if starting_door in door_pair:
            (a,b) = door_pair
            already_pathed_doors.add(b if a == starting_door else a)
    # Reverse the coord→door hash, so we can look up the door labels easily when we hit their coordinates
    goal_coords: dict[coords_type, str] = {v: k for k,v in door_coords.items() if k != starting_door and k not in already_pathed_doors}
    # TODO Just assume ANY space on the EDGE of the grid is a door!
    # EVERY OTHER DOOR is a goal, and we want to find a path to as many as possible, so make them all goals
    starting_coords = door_coords[starting_door]
    num_found_goals = 0

    if not goal_coords:
        return
    num_pathfinding_runs += 1

    # Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
    processed_nodes: dict[coords_type, PathfindingNode] = {}

    # Track the lowest "cost from start to this coord" seen so far for every coordinate, to avoid 
    # re-processing a coordinate (and all paths from it) if we've already found a faster way to get
    # to it (since it's possible in this recursive grid to get to the same coordinate two different ways)
    best_queued_cost: dict[coords_type, int] = {starting_coords: 0}

    # Key is value of f(n) (Total cost from start to reach this node)
    # TODO Make this a list instead of a set? Is it faster?
    unprocessed_nodes: dict[int, set[PathfindingNode]] = collections.defaultdict(set)
    # Add room starting point as initial unprocessed node, with cost 0
    # NOTE: We use Dijkstra's algorithm instead of A* (i.e. no heuristic for estimated distance to goal) because there are multiple goals
    #       It's POSSIBLE that we could speed things up by using a heuristic when few goals remain, but that might be more complex than it's worth
    unprocessed_nodes[0].add(PathfindingNode(coords=starting_coords, cost_from_start=0, distance_to_goal=0))

    while unprocessed_nodes:
        # Use min(...) to pop one of the unprocessed nodes with the lowest f(n) value
        lowest_value_key = min(unprocessed_nodes)
        lowest_value_nodes = unprocessed_nodes.get(lowest_value_key, None)
        if lowest_value_nodes == None:
            raise ValueError('Should not pull None out of unprocessed node list')
        current_node = lowest_value_nodes.pop()
        # Remove the key if the set is now empty so we don't try to pull from it again
        if len(lowest_value_nodes) == 0:
            del unprocessed_nodes[lowest_value_key]
        current_coords = current_node.coords
        # Skip this node if the coords were already processed (since that one had lower cost)
        if current_coords in processed_nodes:
            continue
        processed_nodes[current_coords] = current_node
        num_processed_nodes += 1

        # Check if we've reached a goal
        if (door_label := goal_coords.get(current_coords)) is not None:
            # We've found one of the goals -- cache the shortest path to it that we've just found
            door_pair = frozenset({starting_door, door_label})
            if door_pair in door_pair_path_cache:
                raise ValueError('TRIED TO CACHE A SECOND PATH FOR A PATH ALREADY IN THE CACHE!')
            door_pair_path_cache[door_pair] = current_node.total_cost_from_start
            # Track how many goals we've found so far so we can stop early if we hit all of them
            num_found_goals += 1
            if num_found_goals == len(goal_coords):
                return
            
        # Process all neighbors and put them into the list of unprocessed nodes
        for delta_r, delta_c in NEIGHBOR_DIRECTIONS:
            new_r = current_coords[0] + delta_r
            new_c = current_coords[1] + delta_c
            neighbor = (new_r, new_c)
            if 0 <= new_r < grid_size and 0 <= new_c < grid_size and room.mundane_grid[new_r][new_c] != '#' and neighbor not in processed_nodes:
                new_cost_from_start = current_node.total_cost_from_start + 1
                # Only queue up this neighbor for processing if we haven't already queued it at an equal or lower cost
                if new_cost_from_start < best_queued_cost.get(neighbor, math.inf):
                    best_queued_cost[neighbor] = new_cost_from_start
                    new_node = PathfindingNode(coords=neighbor, cost_from_start=new_cost_from_start, distance_to_goal=0)
                    unprocessed_nodes[new_node.total_distance_to_goal].add(new_node)

# TODO ISSUE TO SOLVE: "edge" doors are indexed based on current level, "inner" doors and pathfinding nodes are indexed based on previous level
#                      Maybe "translate" starting door coords from current_level index to previous-level index, and ensure goal-coords are all previous-level index?

# TODO Use this for recursion level 0 as well for simplicity
# Recursive "grid coords" are regular coords + door index
# e.g. (0, 1, U4) indicates the 4th door on the top edge of the ROOM at (0, 1)
#      while (0, 4, U4) indicates the 4th door on the top edge of the ROOM at (0, 1)
#      at R=2, (0, 0) will contains doors U_0 through U_4, while (0, 1) will contain doors U_5 through U-9, etc.
# starting_door is of format "L_15", "R_47", etc.
def recursive_pathfinding(recursion_level: int, room: Room, starting_door: str):
    global num_pathfinding_runs, num_processed_nodes

    # TODO examine previous recursion-level's pathing information and return early if there is NO valid through the room from the starting door
    # print(f'Pathfinding through room "{room.label}" from door {starting_door}')

    # Calculate the grid coordinates of all doors around the edge of the room
    door_coords = DoorLookupCache(recursion_level)
    
    # Doors that have already had the reverse path calculated should not be used as goals
    door_pair_path_cache = room.valid_paths_at_recursion_level[recursion_level]
    already_pathed_doors = set[str]()
    for door_pair in door_pair_path_cache:
        if starting_door in door_pair:
            (a,b) = door_pair
            already_pathed_doors.add(b if a == starting_door else a)
    # The starting door is also not a valid goal
    already_pathed_doors.add(starting_door)
    # Reverse the coord→door hash, so we can look up the door labels easily when we hit their coordinates
    goal_coords = GoalLookupCache(recursion_level, already_pathed_doors)
    # EVERY OTHER DOOR is a goal, and we want to find a path to as many as possible, so make them all goals
    starting_coords = door_coords[starting_door]
    num_found_goals = 0

    if not goal_coords:
        print(f'Already calculated all paths to/from this door!')
        return
    num_pathfinding_runs += 1

    # Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
    processed_nodes: dict[recursive_coords_type, RecursivePathfindingNode] = {}

    # Track the lowest "cost from start to this coord" seen so far for every coordinate, to avoid 
    # re-processing a coordinate (and all paths from it) if we've already found a faster way to get
    # to it (since it's possible in this recursive grid to get to the same coordinate two different ways)
    best_queued_cost: dict[recursive_coords_type, int] = {starting_coords: 0}

    # Key is value of f(n) (Total cost from start to reach this node)
    # TODO Make this a list instead of a set? Is it faster?
    unprocessed_nodes: dict[int, set[RecursivePathfindingNode]] = collections.defaultdict(set)
    # Add room starting point as initial unprocessed node
    # NOTE: We use Dijkstra's algorithm instead of A* (i.e. no heuristic for estimated distance to goal) because there are multiple goals
    #       It's POSSIBLE that we could speed things up by using a heuristic when few goals remain, but that might be more complex than it's worth
    unprocessed_nodes[0].add(RecursivePathfindingNode(coords=starting_coords, cost_from_start=0, distance_to_goal=0, parent_room=''))

    # TODO Figure out how to handle "each side" of a doorway seam becoming two DISTINCT nodes (e.g. (1, 1, "R1") and (1, 2, "L1") are the SAME door seam :( )
    #      Could pathfind to JUST the matching door IN THIS ROOM and then use a 0-cost (or 1-cost to handle room transitions!) "seam" node 
    #           e.g. pathfind (1, 0, "L6") -> (1, 0, "R7") within the same room (previous information exactly), then add (1, 1, "L7") as the "neighbor" so we can pathfind from there
    #      Otherwise, could switch to using "seams" instead of doors within the room -- would require a paradigm shift, maybe try above 
    while unprocessed_nodes:
        # Use min(...) to pop one of the unprocessed nodes with the lowest f(n) value
        lowest_value_key = min(unprocessed_nodes)
        lowest_value_nodes = unprocessed_nodes.get(lowest_value_key, None)
        if lowest_value_nodes == None:
            raise ValueError('Should not pull None out of unprocessed node list')
        current_node = lowest_value_nodes.pop()
        # Remove the key if the set is now empty so we don't try to pull from it again
        if len(lowest_value_nodes) == 0:
            del unprocessed_nodes[lowest_value_key]
        current_coords = current_node.coords
        # Skip this node if the coords were already processed (since that one had lower cost)
        if current_coords in processed_nodes:
            continue
        processed_nodes[current_coords] = current_node
        # print(f'PROCESSING: {current_coords} with cost {current_node.total_distance_to_goal}')
        num_processed_nodes += 1

        # Check if we've reached a goal
        if (door_label := goal_coords.get(current_coords)) is not None:
            # We've found one of the goals -- cache the shortest path to it that we've just found
            door_pair = frozenset({starting_door, door_label})
            if door_pair in door_pair_path_cache:
                raise ValueError('TRIED TO CACHE A SECOND PATH FOR A PATH ALREADY IN THE CACHE!')
            door_pair_path_cache[door_pair] = current_node.total_cost_from_start
            # print(f'R={recursion_level} GOT THROUGH ROOM "{room.label}" FROM {starting_door} USING {current_node.parent_room[::-1]}')
            # Track how many goals we've found so far so we can stop early if we hit all of them
            num_found_goals += 1
            if num_found_goals == goal_coords.total_possible_goals:
                print(f'FOUND ALL GOALS')
                return

        # Add the "other side" of this door as a neighbor node with +1 cost to simulate "stepping through" the door
        other_side_of_current_door = current_node.get_other_side_of_door(room)
        # Only do this if the "other side" of the door is in the grid
        if 0 <= other_side_of_current_door.coords[0] < grid_size and 0 <= other_side_of_current_door.coords[1] < grid_size and other_side_of_current_door.coords not in processed_nodes:
            # Only queue up this neighbor for processing if we haven't already queued it for processing at an equal or lower cost
            if other_side_of_current_door.total_cost_from_start < best_queued_cost.get(other_side_of_current_door.coords, math.inf):
                # print(f'\tADDING "OTHER SIDE" TO UNPROCESSED NODES: {other_side_of_current_door.coords} with cost {other_side_of_current_door.total_distance_to_goal}')
                best_queued_cost[other_side_of_current_door.coords] = other_side_of_current_door.total_cost_from_start
                unprocessed_nodes[other_side_of_current_door.total_distance_to_goal].add(other_side_of_current_door)

        # Calculate all OTHER DOORS in this room that can be pathed to from this door, using the previous recursion level's pathfinding information
        # TODO Would it speed things up to "peek through" the door and NOT consider the path through THIS room if the NEXT room is a dead-end? Pathfinding will just do that inherently 
        # TODO Get room at current coords in recursive grid
        room_in_recursive_grid = room_dict[room.recursive_grid[current_coords[0]][current_coords[1]]]
        reachable_previous_level_doors = get_paths_to_reachable_doors_at_previous_recursion_level(recursion_level, room_in_recursive_grid, current_coords[2])
        # print(f'\tREACHABLE IN PREVIOUS LEVELS: {reachable_previous_level_doors}')
        for other_door, path_len in reachable_previous_level_doors.items():
            # Calculate other door label in THIS recursion level
            if other_door[0] in {'L', 'R'}:
                door_side, door_index = other_door.split('_')
                door_index = int(door_index)
                # e.g. If current recursion level is 1 and the door is at "L_0" in room (1,0), the matching adjusted index is "L_1" (only door in the 2nd room down)
                # e.g. If current recursion level is 2 and the door is at "L_2" in room (2,0), the matching adjusted index is "L_12" (3nd door in the 3rd room down)
                new_door_index = door_index# + (num_doors_per_cell * current_coords[1])
                new_door = door_side + "_" + str(new_door_index)
            elif other_door[0] in {'U', 'D'}:
                door_side, door_index = other_door.split('_')
                door_index = int(door_index)
                # e.g. If current recursion level is 2 and the door is at "U_3" in room (0,1), the matching adjusted index is "U_8" (3rd door in the 2nd room over)
                new_door_index = door_index# + (num_doors_per_cell * current_coords[0])
                new_door = door_side + "_" + str(new_door_index)
            else:
                raise ValueError('Unexpected door string')
            # Add the other door in this room as a new unprocessed node, using the previously recursion-level's path length information to track cost
            new_coords = (current_coords[0], current_coords[1], new_door)
            if new_coords not in processed_nodes:
                # Add the path length through the room (from the previous recursion level) to the total cost for moving through this grid
                new_cost_from_start = current_node.total_cost_from_start + path_len
                # Only queue up this neighbor for processing if we haven't already queued it at an equal or lower cost
                if new_cost_from_start < best_queued_cost.get(new_coords, math.inf):
                    best_queued_cost[new_coords] = new_cost_from_start
                    new_node = RecursivePathfindingNode(coords=new_coords, cost_from_start=new_cost_from_start, distance_to_goal=0, parent_room=(current_node.parent_room + room.recursive_grid[new_coords[0]][new_coords[1]]))
                    # print(f'\tADDING OTHER DOOR: {new_node.coords} with cost {new_node.total_distance_to_goal}')
                    unprocessed_nodes[new_node.total_distance_to_goal].add(new_node)

        # # TODO BELOW?
        # # Calculate all "neighbors" for this node using the previous recursion level's pathing information
        # # A "neighbor" is the door on the OTHER SIDE of any door that can be reached by this door
        # # We only want to include neighbors that also have valid paths through the room on the other side of that door
        # # e.g. An "exit door" at the top of this grid room is not a valid neighbor if the path inside of that next room is a dead end
        # neighboring_rooms = room.neighbors_of_coords((current_coords[0], current_coords[1]))
        # reachable_previous_level_doors = get_other_doors_reachable_from_this_door_at_previous_recursion_level(recursion_level, room, current_coords[2])
        # doors_with_paths_through_neighboring_room = {}
        # for reachable_door in reachable_previous_level_doors:
        #     # TODO Determine if the next room has any valid paths THROUGH the room from the corresponding door
        #     next_room_door = get_correspoding_next_room_door(reachable_door)
        #     next_room = neighboring_rooms.get(next_room_door[0], None)
        #     if next_room is None:
        #         # No next room (at the edge of the grid)
        #         # TODO THIS MEANS WE SHOULD ADD IT BECAUSE IT'S A GOAL? Translate back to "this level"s coordinates and add to cache!
        #         continue
        #     # Only keep pathfiding if the next room has any paths through it that start at this door
        #     reachable_doors_in_neighbor = get_other_doors_reachable_from_this_door_at_previous_recursion_level(recursion_level, next_room, next_room_door)
        #     if not reachable_doors_in_neighbor:
        #         # No paths through next room, it's a dead end
        #         continue
        #     else:
        #         # Create a new unprocessed node for the starting door of the next room
        #         # TODO Set new unprocessed node coordinates based on THIS level's index by adding <grid_size>*current grid coords

def get_paths_to_reachable_doors_at_previous_recursion_level(current_recursion_level: int, room: Room, door: str) -> dict[str, int]:
    # Door of format "<direction>_<door index>", e.g. "L_12", "U_283", etc.
    door_side, current_door_index = door.split('_')
    current_door_index = int(current_door_index)
    # e.g. If current recursion level is 2 and we're at "L12", the matching previous-level door in the room is "L2"
    previous_level_door_index = current_door_index % int(math.pow(grid_size, current_recursion_level - 1))
    previous_level_door = door_side + "_" + str(previous_level_door_index)
    previous_valid_paths = room.valid_paths_at_recursion_level[current_recursion_level - 1]

    # print(f'CURRENT DOOR: {door}')
    # print(f'PREVIOUS DOOR: {previous_level_door}')
    # print(f'\tPREVIOUS VALID PATHS THROUGH "{room.label}": {previous_valid_paths}')

    reachable_doors = dict[str, int]()
    for door_pair, path_len in previous_valid_paths.items():
        if previous_level_door in door_pair:
            a, b = door_pair
            reachable_doors[b if a == previous_level_door else a] = path_len
    return reachable_doors


def get_other_doors_reachable_from_this_door_at_previous_recursion_level(current_recursion_level: int, room: Room, door: str) -> set[str]:
    # Door of format "<direction>_<door index>", e.g. "L_12", "U_283", etc.
    door_side, current_door_index = door.split('_')
    current_door_index = int(current_door_index)
    # e.g. If current recursion level is 2 and we're at "L12", the matching previous-level door in the room is "L2"
    previous_level_door_index = current_door_index % int(math.pow(grid_size, current_recursion_level - 1))
    previous_level_door = door_side + "_" + str(previous_level_door_index)
    
    previous_valid_paths = room.valid_paths_at_recursion_level[current_recursion_level - 1]
    # TODO Would it be more performant to pre-emptively keep an inverted cache of "door label to door-pair sets" for this lookup?
    reachable_doors = set[str]()
    for door_pair in previous_valid_paths:
        if previous_level_door in door_pair:
            a, b = door_pair
            reachable_doors.add(b if a == previous_level_door else a)
    return reachable_doors

CORRESPONDING_DOOR_TRANS = str.maketrans('UDLR', 'DURL')
def get_correspoding_next_room_door(door: str) -> str:
    # Door of format "L_1235", "D_12", etc.
    return door.translate(CORRESPONDING_DOOR_TRANS)

room_dict: dict[str, Room] = {}
grid_size: int = -1
def read_file(filename: str):
    global grid_size
    # Parse the file into a cache of Rooms and their data, keyed by Room label (since that's what's in the grids)
    lines = Path(filename).read_text(encoding="utf-8").split('Room ')
    for room_data in lines[1::]:
        parts = room_data.split('\n\n')
        room_label = parts[0][1:2]
        recursive_grid = parts[1].split('\n')
        mundane_grid = parts[2].split('\n')
        room = Room(room_label, [list(item) for item in recursive_grid], [list(item) for item in mundane_grid])
        room_dict.setdefault(room_label, room)
        if len(room.mundane_grid[0]) != len(room.mundane_grid):
            raise ValueError("Got an unexpected non-square room!")
        if grid_size > 0 and len(room.mundane_grid) != grid_size:
            raise ValueError("Room grid sizes are not consistent!")
        grid_size = len(room.mundane_grid)

# def recursive_pathfinding(recursion_level: int, room_str: str, starting_door: str):
#     # TODO Use pathfinding to FULLY map out the paths to all other doors from this starting door
#     # Validate that starting door is VALID for this recursion level
#     door_side, door_index = (starting_door[0:1], int(starting_door[1:]))
#     if door_index > math.pow(grid_size, recursion_level):
#         print(f'Recived input door {starting_door} that should not exist at recursion level {recursion_level}!')
#         raise ValueError('Recived input door that should not exist at this recursion level!')
#     print(f'DOOR SIDE: {door_side} | DOOR INDEX: {door_index}')

# # Find the shortest path across Room T with the given level of "recursive deployments", starting at ANY LEFT door and ending at ANY RIGHT door
# def part_1(recursion_level: int):
#     # TODO Do all doors, for now test with a confirmed path to get the algorithm right
#     # TODO Use MUNDANE values for lengths of paths from door to door at recursion level 1
#     # TODO When pathfinding is FINISHED, we want to have cached the LENGTH of the path from L2(2,0) to EVERY other door (or -1 if no path exists) after ONE algorithm run
#     recursive_pathfinding(1, 'T', 'L2')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 12: Unfathomable Workshop ===')
    script_dir = Path(__file__).resolve().parent
    read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PREPROCESSING ===')
    calculate_pathfinding_for_recursion_level(0)
    timer.checkpoint('Preprocessing')

    print('\t=== PART 01 ===')
    # FOR TESTING:
    #   With sample input, the shortest path in Room T from L2 (middle left door at (2, 0)) to R2 (middle right door at (2, 4)) is:
    #       92tt9    
    #       2929t         
    #       TTt2T == T→T→t 2→T
    #       ttt29        ↓ ↑
    #       99t9t        t→2
    #   In fact, (based on manual checking) this is the ONLY valid path to ANY other door in the room, all other doors are UNREACHABLE
    #   Use this to verify recursion algorithm is working!

    # TODO Test with recursion level 1 + 2 to verify pathfiding is working as expected
    desired_recursion_level = 9
    for i in range(1, desired_recursion_level+1):
        calculate_pathfinding_for_recursion_level(i)
        timer.checkpoint(f'Calculating R={i}')
        print('---')
    for room in room_dict.values():
        for i in range(0, desired_recursion_level+1):
            print(f'PATHS THROUGH "{room.label}" AT R={i}: {room.valid_paths_at_recursion_level[i]}')
        print('---')

    # TODO This takes a long time to run, even on sample input -- inspect how R=2 is doing pathfinding to ensure it's not doing more work than is necessary?
    # for i in range(1,8):
    #     calculate_pathfinding_for_recursion_level(i)
    # for room in room_dict.values():
    #     for i in range(1,9):
    #         print(f'PATHS THROUGH "{room.label}" AT R={i}: {room.valid_paths_at_recursion_level[i]}')
    #     print('---')
    # timer.checkpoint('Part 01')

    # print('\t=== PART 02 ===')
    # TODO Do stuff
    # timer.checkpoint('Part 02')

    timer.total()