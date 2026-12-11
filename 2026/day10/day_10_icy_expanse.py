from pathlib import Path
from typing import TypedDict
import math
import aaw_utils

# === INITIAL THOUGHTS ===
#   Use A* pathfinding algorithm to find the shortest path to the goal
#   
#   Assumptions: There is ONE goal for each robot (hopefully this is true in Part 2, if not I *think* it can be adjusted to work)
# 
#   Possibly faster, naive method: Use the circuit-tracing logic from previous day to "trace" the whole set of points
#     from the robot to the goal shelter and calculate shortest path from that? That's basically half of the A* algorithm anyway, though
# 
#   Just try A*!
# 
#   HOW TO A*:  
#       Keep two lists: "processed nodes" and "unprocessed nodes"
#           Each element of the list contains:
#               - the coordinates of the node itself
#               - the "parent" of the node (what node we moved from to get here) -- may be easiest to just store "movement direction" (up/down/left/right) for answer
#               - the "total cost" of moving from the START to this node (how many moves got us here)
#               - the "estimated distance" to the goal, IGNORING obstacles (sum of x,y differences between here and goal)
#                   - this MUST NOT OVERESTIMATE the distance -- sum of x,y differences is fine as it's always a shortest possible path ignoring obstacles
#               - the "estimated total cost to get to the goal" value f(n) = g(n) + h(n) where g(n) is the "total cost" from above and h(n) is the "distance to the goal" from above
# 
#       Start with an empty processed list and an unprocessed list with JUST the starting robot position
#       Do this in a loop, while there are unprocessed nodes:
#           Pull the node with the lowest "estimated total cost to get to the goal" value (f(n)) and add it to the list of processed nodes
#           If we pulled the GOAL node, stop and trace BACK from the goal node to the start by following the "parent" pointers to determine final cost
#           Otherwise, for each neighbor:
#               Calculate the values listed above to create the element
#               Add it to the list of unprocessed nodes
# 
#   First plan:
#       Parse input into multiple 2D grids, one for each region (separated by a blank line)
#       In each region:
#           - Find the coordinates of all Robots (@) and all Shelters (S)
#           - Apply the A* pathfinding algorithm to each Robot, with ANY shelter as valid goal coordinates
#       Use these results to tally the number of instructions required to compete each region
#       Multiply the region totals together to get the answer
# 
#   EDIT: Maybe try using Djikstra's algorithm first (h(n) is always 0) for simplicity? 
#         This make it a simple breadth-first search rather than "guessing" towards the nearest goal.
#         If using A*, should either make g(n) the minimum estimated cost for ALL goals, or try to ensure each robot has one single goal if possible
# 
#         This worked fine
# 
# === PART 02 THOUGHTS ===
#   Would simply adjusting the algorithm to check ALL THREE ROBOTS AT ONCE work?
# 
#   e.g. Assuming Djikstra's is used:
#       - "coordinate" of a node to process would become the SET of all robot coordinates (order doesn't matter because the robots are all contained and cannot cross)
#       - f(n) for a node would become the SUM of g(n) for all robots at their positions

type region_type = list[list[str]]
regions: list[region_type] = []

type coords_type = tuple[int,int]

# Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
type processed_nodes_dict = dict[coords_type, PathfindingNode]

class PathfindingNode():
    def __init__(self, char: str, coords: coords_type, parent_coords: tuple[str, coords_type] | None, cost_from_start: int, estimated_to_goal: int):
        self.char = char
        self.coords = coords
        self.parent_movement_and_coords = parent_coords
        self.total_cost_from_start = cost_from_start
        self.estimated_distance_to_goal = estimated_to_goal
        self.estimated_total_distance_to_goal = cost_from_start + estimated_to_goal
        self.fn = self.estimated_total_distance_to_goal
        self.gn = self.total_cost_from_start
        self.hn = self.estimated_distance_to_goal

class PathfidingNodeDict(TypedDict):
    char: str
    coords: coords_type
    parent_coords: coords_type | None
    total_cost_from_start: int # g(n)
    estimated_distance_to_goal: int # h(n)
    estimated_total_cost_to_goal: int # f(n)

def read_file(filename: str):
    global regions
    region_strings = Path(filename).read_text(encoding="utf-8").split('\n\n')
    for item in region_strings:
        regions.append([list(line) for line in item.split('\n') if line])

def print_regions():
    for region in regions:
        for line in region:
            print(f'\t\t{"".join(line)}')
        print()

def coords_within_region(coords: coords_type, region: region_type) -> bool:
    return 0 <= coords[0] < len(region) and 0 <= coords[1] <= len(region[0])

def get_path_to_node(processed_nodes: processed_nodes_dict, node: PathfindingNode) -> str:
    movement_string = ''
    current_node = node
    while current_node.parent_movement_and_coords is not None:
        movement_string += current_node.parent_movement_and_coords[0]
        next_node_coords = current_node.parent_movement_and_coords[1]
        current_node = processed_nodes.get(next_node_coords)
        if current_node is None:
            print(f'Could not find next node {next_node_coords[1]} in list of processed nodes: {processed_nodes}')
            raise ValueError('Could not find next node in list of processed nodes')
    # Reverse the movement string, since we built it from goal to start
    return movement_string[::-1]

def pathfind_all_robots_in_region(region: region_type):
    robots_to_process = set[coords_type]()
    shelters_available = set[coords_type]()
    # Find the coordinates of all robots (@) and all shelters (S)
    for row in range(len(region)):
        for col in range(len(region[0])):
            char = region[row][col]
            if char == '@':
                robots_to_process.add((row, col))
            elif char == 'S':
                shelters_available.add((row, col))

    # Start pathfinding for each robot
    robot_paths: list[str] = []
    while robots_to_process:
        # Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
        processed_nodes: processed_nodes_dict = {}
        # Key is value of f(n) -- add robot starting point as initial unprocessed node
        unprocessed_nodes: dict[int, set[PathfindingNode]] = {
            0: {PathfindingNode(char='@', coords=robots_to_process.pop(), parent_coords=None, cost_from_start=0, estimated_to_goal=0)}
        }
        while unprocessed_nodes:
            # Use min(...) to pop the unprocessed node with the lowest f(n) value (or one of them at random if there are multiple) and start processing it
            lowest_value_key = min(unprocessed_nodes)
            lowest_value_nodes = unprocessed_nodes.get(lowest_value_key)
            if lowest_value_nodes == None:
                raise ValueError('Should not pull None out of unprocessed node list')
            current_node = lowest_value_nodes.pop()
            # Remove the key if the set is now empty so we don't try to pull from it again
            if len(lowest_value_nodes) == 0:
                unprocessed_nodes.pop(lowest_value_key)
            processed_nodes.setdefault(current_node.coords, current_node)
            # Check if we just reached a Shelter
            current_coords = current_node.coords
            if region[current_coords[0]][current_coords[1]] == 'S':
                # Calculate the path used to get to this shelter by tracing back up the parent nodes
                robot_paths.append(get_path_to_node(processed_nodes, current_node))
                break

            # Process all neighbors and put them into the list of unprocessed nodes if they are valid paths
            for adjustment in ((-1,0), (1,0), (0,1), (0,-1)):
                adjusted_coordinates = (current_coords[0] + adjustment[0], current_coords[1] + adjustment[1])
                if not coords_within_region(adjusted_coordinates, region) or processed_nodes.get(adjusted_coordinates):
                    continue
                neighbor_char = region[adjusted_coordinates[0]][adjusted_coordinates[1]]
                # Skip obstructions
                if neighbor_char != '#':
                    # Build a new node based on this neighboring location and add it to the list to process
                    new_cost_from_start = current_node.total_cost_from_start + 1
                    if adjusted_coordinates[0] == current_node.coords[0] - 1:
                        movement_from_parent = ('U', current_coords)
                    elif adjusted_coordinates[0] == current_node.coords[0] + 1:
                        movement_from_parent = ('D', current_coords)
                    elif adjusted_coordinates[1] == current_node.coords[1] - 1:
                        movement_from_parent = ('L', current_coords)
                    elif adjusted_coordinates[1] == current_node.coords[1] + 1:
                        movement_from_parent = ('R', current_coords)
                    else:
                        print(f'COULD NOT DETERMINE MOVEMENT DIRECTION FROM {current_node.coords} TO {adjusted_coordinates}')
                        raise ValueError('Could not determine movement direction')
                    new_node = PathfindingNode(neighbor_char, adjusted_coordinates, movement_from_parent, new_cost_from_start, 0)
                    unprocessed_nodes.setdefault(new_node.estimated_total_distance_to_goal, set[PathfindingNode]())
                    unprocessed_nodes.get(new_node.estimated_total_distance_to_goal, set()).add(new_node)
    return robot_paths

def part_1():
    shortest_region_solutions: list[int] = []
    for idx, region in enumerate(regions):
        robot_paths = pathfind_all_robots_in_region(region)
        print(f'\t\t= REGION {idx + 1} =')
        print(f'\t\t\tPROCESSED ROBOTS: {len(robot_paths)}')
        print(f'\t\t\t\tROBOT PATHS:')
        for path in robot_paths:
            print(f'\t\t\t\t({len(path):3d}) {path}')
        shortest_region_solutions.append(sum([len(path) for path in robot_paths]))
    print()
    print(f'\t\tLENGTHS MULTIPLIED: {math.prod(shortest_region_solutions)}')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 10: Icy Expanse ===')
    script_dir = Path(__file__).resolve().parent
    read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    # print_regions()
    part_1()
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()