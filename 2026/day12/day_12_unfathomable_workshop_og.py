from pathlib import Path
import aaw_utils
from typing import NamedTuple, Literal
import math

# Start by just doing the T grid with the mundane grids, so we get the caching working
# 2 Concepts for things we want to "Cache" on a mundane grid:
#   - The cost to get from one door of a room to the other door, keyed like ('L', 'T', 'R') (left door of room 'T' to the right door)
#   - Which "room seams" are valid passthroughs or not, keyed like ('U', 'T', 'R', 't') (moving from the TOP entrance of 'T', RIGHT, to 't' is VALID or NOT VALID movement)
# Each of these gets calculated ONCE, then we can just look up the values whenever these rooms come up in this arrangement again

class PathfindingNode():
    def __init__(self, coords: coords_type, cost_from_start: int, distance_to_goal: int):
        self.coords = coords
        self.total_cost_from_start = cost_from_start
        self.distance_to_goal = distance_to_goal
        self.total_distance_to_goal = cost_from_start + distance_to_goal
        # self.fn = self.total_distance_to_goal
        # self.gn = self.total_cost_from_start
        # self.hn = self.distance_to_goal

class Room():
    def __init__(self, label: str, recursive_grid: list[list[str]], mundane_grid: list[list[str]]):
        self.label = label
        self.recursive_grid = recursive_grid
        self.mundane_grid = mundane_grid

        # Store this rooms path information PER RECURSION LEVEL
        # INNER Key/Value pair is Door Pair → Path Length (e.g "{R12,U16} → 4")
        # OUTER Key/Value pair is Recursion Level → above
        self.valid_paths_at_recursion_level: dict[int, dict[frozenset[str], int]] = dict()

        # TODO Below is only for mundane...
        # Precalculate coords of doors for easy usage
        num_rows = len(self.mundane_grid)
        num_cols = len(self.mundane_grid[0])
        middle_row = num_rows // 2
        middle_col = num_cols // 2
        # Doors Per Side = 5^<Recursion Level>
        # R0 = 1 door per side
        # R1 = 5 doors per side
        # R2 = 25 doors per side
        # etc.
        self.door_coords: dict[str, coords_type] = {
            'U': (0,          middle_col),
            'D': (num_rows-1, middle_col),
            'L': (middle_row, 0),
            'R': (middle_row, num_cols-1)
        }

# TODO Clean up below
# Key of Room Name, Value of:
#   Key of Door Pair, Value of Path Length
path_length_cache: dict[str, dict[frozenset[str], int]] = dict()

# Mundane Path-length cache
NO_PATH = -1
type direction = Literal['L','R','U','D']
# NOTICED PATTER: Order of doors doesn't matter! R->D and D->R are the SAME LENGTH (since it's the same path in reverse!)
class MundanePathKey(NamedTuple):
    room_label: str
    doors: frozenset[str]
# Value is the shortest path length to get from start_side to end_side for this Room, which NEVER changes
# If this value is -1, there is NO path from the desired start_side to the end_side within this room
# TODO IS THIS ALSO TRUE FOR THE RECURSIVE GRID???
mundane_path_cache = dict[MundanePathKey, int]()

# Room Seam cache # TODO IS THIS NEEDED? Just use a sentinel value of "-1" for "it's not possible"!
class RoomSeamKey(NamedTuple):
    start_side: direction
    start_room: str
    movement_direction: direction
    end_room: str
# TODO 
# Value is whether it's possible to travel between rooms in the given direction (e.g. ('U','T','R','t') cache if it's possible to move from the TOP door of T, exit the RIGHT door of T into the LEFT door of t)
# room_seam_cache = dict[RoomSeamKey, bool]()
# TODO Recursive path cache

# Misc types for clarity and safety
type coords_type = tuple[int,int]

room_dict: dict[str, Room] = {}
def read_file(filename: str):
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

ALL_DIRECTIONS_SET: set[direction] = {'U', 'D', 'L', 'R'}
NEIGHBOR_DIRECTIONS: tuple[tuple[direction, int, int], ...] = (
    ('U', -1,  0),
    ('D',  1,  0),
    ('L',  0, -1),
    ('R',  0,  1),
)

total_runs = 0
total_processed_nodes = 0
def precalculate_mundane_pathing():
    # For now just do T for proof-of-concept
    rooms = room_dict.keys()
    for room_str in rooms:
        room = room_dict[room_str]
        path_length_cache[room.label] = {}
        for entrance in ALL_DIRECTIONS_SET:
            # Calculate and cache the shortest paths from this door to all other doors in this room
            mundane_pathfinding(room, entrance)
    print(f'\t\tPreprocessed {len(room_dict.keys())} Rooms!')
    # TODO NAIVE METHOD: 216 PATHFINDING RUNS, 72 VALID PATHS OUT OF 216 POSSIBLE! TAKES ~.020s
    #      NEWER METHOD: 108 PATHFINDING RUNS, 72 VALID PATHS OUT OF 216 POSSIBLE! TAKES ~.011s
    print(f'\t\tFound {sum(1 for path_len in mundane_path_cache.values() if path_len > 0)} valid paths out of {len(mundane_path_cache)}')
    # for key, path_len in mundane_path_cache.items():
    #     if path_len >= 0:
    #         print(f'{key.room_label} | {set(key.doors)} | {path_len}')
    print(f'TOTAL PATHFINDING RUNS: {total_runs}')
    print(f'TOTAL PROCESSED NODES:  {total_processed_nodes}')


    # for room_label, door_pair_length_cache in path_length_cache.items():
    #     print(f'=== Room "{room_label}" ===')
    #     for door_pair, path_length in door_pair_length_cache.items():
    #         print(f'\t{set(door_pair)}: {path_length}')
    num_rooms = len(room_dict)
    num_doors = int(math.pow(5, 0)) * 4
    print(f'NUM ROOMS: {num_rooms} | NUM DOORS: {num_doors}')
    possible_paths_per_room = (num_doors * (num_doors-1)) // 2
    print(f'\t\tProcessed {len(path_length_cache.values())} rooms!')
    print(f'\t\tFound {sum(sum(1 for item in door_path_length_dict.values()) for door_path_length_dict in path_length_cache.values())} valid paths out of {num_rooms * possible_paths_per_room}!')

# Use A* pathfinding to find the shortest distance from one door to another door for the input room
# Simply returns the LENGTH of that sortest path
def mundane_pathfinding(room: Room, start_side: direction) -> None:
    global total_runs, total_processed_nodes
    num_grid_rows = len(room.mundane_grid)
    num_grid_cols = len(room.mundane_grid[0])
    starting_coords = room.door_coords[start_side]

    # TODO Better method of "only pulling doors that we haven't already found the path to"
    # EVERY OTHER DOOR is a goal, and we want to find a path to as many as possible
    # Reverse the coord→door hash, so we can look up the door labels easily when we hit their coordinates
    goal_coords: dict[coords_type, str] = {v: k for k,v in room.door_coords.items()}
    del goal_coords[starting_coords]
    # Doors that have already had the reverse path calculated should not be used as goals
    for key in mundane_path_cache.keys():
        if key.room_label == room.label and start_side in key.doors:
            (door,) = key.doors - {start_side}
            del goal_coords[room.door_coords[door]]
    if not goal_coords:
        return
    total_runs += 1

    # Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
    processed_nodes: dict[coords_type, PathfindingNode] = {}

    # Track the lowest "cost from start to this coord" seen so far for every coordinate, to avoid 
    # re-processing a coordinate (and all paths from it) if we've already found a faster way to get
    # to it (since it's possible in this recursive grid to get to the same coordinate two different ways)
    best_queued_cost: dict[coords_type, int] = {starting_coords: 0}

    # Key is value of f(n)
    # TODO Make this a list instead of a set? Is it faster?
    unprocessed_nodes: dict[int, set[PathfindingNode]] = {
        # Add room starting point as initial unprocessed node
        # NOTE: We use Dijkstra's algorithm instead of A* (i.e. no heuristic for estimated distance to goal) because there are multiple goals
        #       It's POSSIBLE that we could speed things up by using a heuristic when few goals remain, but that might be more complex than it's worth
        0: { PathfindingNode(coords=starting_coords, cost_from_start=0, distance_to_goal=0)}
    }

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
        total_processed_nodes += 1
        # Check if we've reached the goal
        if (door_label := goal_coords.get(current_coords)) is not None:
            # We've found one of the goals -- cache the shortest path to it that we've just found
            door_pair = frozenset({start_side, door_label})
            if door_pair in path_length_cache[room.label]:
                raise ValueError('TRIED TO CACHE A SECOND PATH FOR A PATH ALREADY IN THE CACHE!')
            path_length_cache[room.label].setdefault(door_pair, current_node.total_cost_from_start)
            # TODO REMOVE BELOW
            cache_key = MundanePathKey(room.label, frozenset({start_side, door_label}))
            if cache_key in mundane_path_cache:
                # We've already calculated the reverse of this path, no need to do it again
                raise ValueError('TRIED TO CACHE A SECOND PATH FOR A PATH ALREADY IN THE CACHE!')
            mundane_path_cache[cache_key] = current_node.total_cost_from_start
            # TODO REMOVE ABOVE
            # Remove the goal from the goal set, so we can easily iterate through the "no valid path" case later
            del goal_coords[current_coords]
            if not goal_coords:
                # If no more goals remain, stop early
                return


        # Process all neighbors and put them into the list of unprocessed nodes
        for _, delta_r, delta_c in NEIGHBOR_DIRECTIONS:
            new_r = current_coords[0] + delta_r
            new_c = current_coords[1] + delta_c
            neighbor = (new_r, new_c)
            if 0 <= new_r < num_grid_rows and 0 <= new_c < num_grid_cols and room.mundane_grid[new_r][new_c] != '#' and neighbor not in processed_nodes:
                new_cost_from_start = current_node.total_cost_from_start + 1
                # Only queue up this neighbor for processing if we haven't already queued it at an equal or lower cost
                if new_cost_from_start < best_queued_cost.get(neighbor, 1_000_000_000):
                    best_queued_cost[neighbor] = new_cost_from_start
                    new_node = PathfindingNode(coords=neighbor, cost_from_start=new_cost_from_start, distance_to_goal=0)
                    unprocessed_nodes.setdefault(new_node.total_distance_to_goal, set()).add(new_node)
    # TODO Just DON'T do this -- we can assume that the previous level is FULLY done and interpret "no key" as "no path"
    # Iterate through the doors we didn't find a valid path to
    for door_label in goal_coords.values():
        cache_key = MundanePathKey(room.label, frozenset({start_side, door_label}))
        if cache_key in mundane_path_cache:
            raise ValueError('TRIED TO CACHE "no valid path" FOR DOOR ALREADY IN CACHE!')
        # Use a sentinel value to represent "no valid path"
        mundane_path_cache[cache_key] = NO_PATH

def recursive_pathfinding(recursion_level: int, room_str: str, starting_door: str):
    # TODO Use pathfinding to FULLY map out the paths to all other doors from this starting door
    # Validate that starting door is VALID for this recursion level
    door_side, door_index = (starting_door[0:1], int(starting_door[1:]))
    if door_index > math.pow(5, recursion_level):
        print(f'Recived input door {starting_door} that should not exist at recursion level {recursion_level}!')
        raise ValueError('Recived input door that should not exist at this recursion level!')
    print(f'DOOR SIDE: {door_side} | DOOR INDEX: {door_index}')

# Find the shortest path across Room T with the given level of "recursive deployments", starting at ANY LEFT door and ending at ANY RIGHT door
def part_1(recursion_level: int):
    # TODO Do all doors, for now test with a confirmed path to get the algorithm right
    # TODO Use MUNDANE values for lengths of paths from door to door at recursion level 1
    # TODO When pathfinding is FINISHED, we want to have cached the LENGTH of the path from L2(2,0) to EVERY other door (or -1 if no path exists) after ONE algorithm run
    recursive_pathfinding(1, 'T', 'L2')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 12: Unfathomable Workshop ===')
    script_dir = Path(__file__).resolve().parent
    read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PREPROCESSING ===')
    precalculate_mundane_pathing()
    timer.checkpoint('Preprocessing')

    print('\t=== PART 01 ===')
    # TODO Test with just recursion level 1 and a single starting door
    # FOR TESTING:
    #   With sample input, the shortest path in Room T from L2 (middle left door at (2, 0)) to R2 (middle right door at (2, 4)) is:
    #       92tt9    
    #       2929t         
    #       TTt2T == T→T→t 2→T
    #       ttt29        ↓ ↑
    #       99t9t        t→2
    #   In fact, (based on manual checking) this is the ONLY valid path to ANY other door in the room, all other doors are UNREACHABLE
    #   Use this to verify recursion algorithm is working!
    part_1(1)
    # TODO Test with recursion level 2 and a single starting door, verifying it "drills down" and caches paths for R=1
    # TODO Test with just recursion level 1 and ALL LEFT starting doors
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()