from pathlib import Path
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
#         This makes it a simple breadth-first search rather than "guessing" towards the nearest goal.
#         If using A*, should either make g(n) the minimum estimated cost for ALL goals, or try to ensure each robot has one single goal if possible
# 
#         This worked fine
# 
# === PART 02 THOUGHTS ===
#   Would simply adjusting the algorithm to check ALL THREE ROBOTS AT ONCE work?
# 
#   e.g. Assuming Djikstra's is used:
#       - "coordinate" of a node to process would become the SET of all robot coordinates (order doesn't matter because the robots are all contained and cannot cross)
#           - If it does matter, this could be a list instead of a set, which would be slower for checking equality/membership
#       - f(n) for a node would become the SUM of g(n) for all robots at their positions
#       - There would still be only 4 "neighbors" for each node of the algorithm because all robots must move in the same direction
#           - If ALL robots cannot move in a direction, skip it
#           - Otherwise, the "neighbor" node is the set of points for all robots after moving the ones that are able
#
#   THIS WORKS, BUT ISN'T FAST FOR LARGE GRIDS OR MANY ROBOTS
#   Try using A* algorithm? Need to be able to find a SPECIFIC goal for each robot
#       Pattern: Robots always start in the top left and the Shelter is always in the bottom right -- scan down->right until we hit S to find the "associated" goal
#           DON'T NEED TO DO THIS! Just store the COLUMN of all shelters and assume the first one that is >= the robot's column-position is the robot's goal
#       It would probably be easiest to move from SETs of coordinates (robot position)
#   IT WORKS HALLELUJAH but it's still pretty slow because the estimate is wildly off if there are a lot of obstacles in the way
#   
#   Plan: Stop estimating distance to goal and actually calculate number of instructions it takes to get to the goal
#       - create a DICT of coodrdinate -> int calculations -- this will hold the ACTUAL distance from any given coordinate to the proper goal and is initially empty
#       - Each time we need to find "distance from here to the goal":
#           - Check and see if our "distance from here to the goal" has already been calculated by pulling the current position from this dict
#           - If not, use the pathfinding from part 1 to calculate the optimal path from here to the goal, and store it in the dict
#           - This way, every position in the grid has distance calculated at most ONCE, but sometimes it's not needed and isn't calculated at all
#       - Use this information to ACCURATELY determine how far away each robot is from the goal (accounting for obstacles)
#       - This will make the "guess" much more helpful in determining a possible "best next instruction"
#   Could also precompute the whole grid? Not sure if that'd be 'faster'

type region_type = list[list[str]]
regions: list[region_type] = []

type coords_type = tuple[int,int]

# Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
type processed_nodes_dict = dict[coords_type, PathfindingNode]

class PathfindingNode():
    def __init__(self, coords: coords_type, parent_coords: tuple[str, coords_type] | None, cost_from_start: int, estimated_to_goal: int):
        self.coords = coords
        self.parent_movement_and_coords = parent_coords
        self.total_cost_from_start = cost_from_start
        self.estimated_distance_to_goal = estimated_to_goal
        self.estimated_total_distance_to_goal = cost_from_start + estimated_to_goal
        self.fn = self.estimated_total_distance_to_goal
        self.gn = self.total_cost_from_start
        self.hn = self.estimated_distance_to_goal

# === Part 2 Types ===
# Main difference between this and the Part 1 class is that we are working with SETS of coordinates, to track all robots in a region at once
type unified_coords_type = set[coords_type]
# Key is SET of coordinates for all robots at this node, so we can easily pull nodes out by coordinate-sets
type unified_processed_nodes_dict = dict[frozenset[coords_type], UnifiedPathfindingNode]
class UnifiedPathfindingNode():
    def __init__(self, coords: unified_coords_type, parent_coords: tuple[str, unified_coords_type | frozenset[coords_type]] | None, cost_from_start: int, estimated_to_goal: int):
        self.coords = frozenset(coords)
        self.parent_movement_and_coords = parent_coords
        self.total_cost_from_start = cost_from_start
        self.estimated_distance_to_goal = estimated_to_goal
        self.estimated_total_distance_to_goal = cost_from_start + estimated_to_goal
        self.fn = self.estimated_total_distance_to_goal
        self.gn = self.total_cost_from_start
        self.hn = self.estimated_distance_to_goal

    def __eq__(self, other): # type: ignore
        if not isinstance(other, UnifiedPathfindingNode):
            return False
        return self.coords == other.coords and self.total_cost_from_start == other.total_cost_from_start

    def __hash__(self):
        return hash((self.coords, self.total_cost_from_start))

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
    return 0 <= coords[0] < len(region) and 0 <= coords[1] < len(region[0])

def get_path_to_node(processed_nodes: processed_nodes_dict, node: PathfindingNode) -> str:
    movement_string = ''
    current_node = node
    while current_node.parent_movement_and_coords is not None:
        movement_string += current_node.parent_movement_and_coords[0]
        next_node_coords = current_node.parent_movement_and_coords[1]
        current_node = processed_nodes.get(next_node_coords)
        if current_node is None:
            print(f'Could not find next node {next_node_coords} in list of processed nodes: {processed_nodes}')
            raise ValueError('Could not find next node in list of processed nodes')
    # Reverse the movement string, since we built it from goal to start
    return movement_string[::-1]

def part_1_dijkstra_find_shortest_path_from_coord_to_goal(region: region_type, starting_coords: coords_type) -> str:
    # Key is coordinate of the processed node, so we can easily pull nodes out by coordinate
    processed_nodes: processed_nodes_dict = {}
    # Track the lowest cost from start to coord seen so far for every coordinate
    best_queued_cost: dict[coords_type, int] = {starting_coords: 0}
    # Key is value of f(n) -- add robot starting point as initial unprocessed node
    unprocessed_nodes: dict[int, set[PathfindingNode]] = {
        0: {PathfindingNode(coords=starting_coords, parent_coords=None, cost_from_start=0, estimated_to_goal=0)}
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
            del unprocessed_nodes[lowest_value_key]
        current_coords = current_node.coords
        # Skip this node if the coords were already processed (since that one had lower cost)
        if current_coords in processed_nodes:
            continue
        processed_nodes[current_coords] = current_node
        # Check if we just reached a Shelter
        if region[current_coords[0]][current_coords[1]] == 'S':
            # Calculate the path used to get to this shelter by tracing back up the parent nodes
            return get_path_to_node(processed_nodes, current_node)

        # Process all neighbors and put them into the list of unprocessed nodes if they are valid paths
        for adjustment in ((-1,0), (1,0), (0,1), (0,-1)):
            adjusted_coordinates = (current_coords[0] + adjustment[0], current_coords[1] + adjustment[1])
            if not coords_within_region(adjusted_coordinates, region) or processed_nodes.get(adjusted_coordinates):
                continue
            neighbor_char = region[adjusted_coordinates[0]][adjusted_coordinates[1]]
            # Skip obstructions
            if neighbor_char != '#':
                new_cost_from_start = current_node.total_cost_from_start + 1
                # Only queue up this neighbor for processing if we haven't already queued it at an equal or lower cost
                if new_cost_from_start >= best_queued_cost.get(adjusted_coordinates, 1_000_000_000):
                    continue
                best_queued_cost[adjusted_coordinates] = new_cost_from_start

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
                new_node = PathfindingNode(adjusted_coordinates, movement_from_parent, new_cost_from_start, 0)
                unprocessed_nodes.setdefault(new_node.estimated_total_distance_to_goal, set()).add(new_node)
    raise ValueError('Could not find path to a valid goal!')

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
        robot_paths.append(part_1_dijkstra_find_shortest_path_from_coord_to_goal(region, robots_to_process.pop()))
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

# === PART 02 ===
# The initial empty dict of distance-to-goal calculations
# Key is coordinates we want to start at and reach the goal
# Value is distance to the goal
# NOTE: This is specific to a single region, so this gets RESET when we move to a new region!
distance_from_coords_to_goal = dict[coords_type, int]()
def pathfind_unified_movement_in_region(region: region_type) -> str:
    global distance_from_coords_to_goal
    distance_from_coords_to_goal = dict[coords_type, int]()
    all_robots = set[coords_type]()
    shelters_available = set[coords_type]()
    # Find the coordinates of all robots (@) and all shelters (S)
    for row in range(len(region)):
        for col in range(len(region[0])):
            char = region[row][col]
            if char == '@':
                all_robots.add((row, col))
            elif char == 'S':
                shelters_available.add((row, col))

    # Pathfind for ALL robots at once, with unified movement
    # Key is the SET of coordinates for all robot positions
    processed_nodes: unified_processed_nodes_dict = {}
    unprocessed_nodes: dict[int, set[UnifiedPathfindingNode]] = {
        0: {UnifiedPathfindingNode(coords=all_robots, parent_coords=None, cost_from_start=0, estimated_to_goal=get_remaining_cost_for_unified_coords(region, all_robots, shelters_available))}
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
        # Add this set of coords we're about to process to the processed set so we don't re-process it
        processed_nodes.setdefault(frozenset(current_node.coords), current_node)

        # Check if we just reached a Shelter
        current_coords = current_node.coords
        if all(region[coords[0]][coords[1]] == 'S' for coords in current_coords):
            # Calculate the path used to get to this point (all robots at a shelter) by tracing back up the parent nodes
            return get_unified_path_to_node(processed_nodes, current_node)

        # Process all neighbors and put them into the list of unprocessed nodes if they are valid paths
        for idx, adjustment in enumerate(((-1,0), (1,0), (0,1), (0,-1))):
            robots_moved = 0
            adjusted_coordinates: unified_coords_type = set()
            # Adjust each robot's coordinates according to movement, but only keep the movements that are valid
            for coords in current_coords:
                adjusted = aaw_utils.add_coords(coords, adjustment)
                if is_valid_movement_location(adjusted, region):
                    # This robot was able to move in the direction, apply the movement
                    robots_moved += 1
                    adjusted_coordinates.add(adjusted)
                else:
                    # Robot could not move in that direction, don't apply the movement
                    adjusted_coordinates.add(coords)
            # Only add this "neighbor" node to the list of nodes to check if any robots would actually move due to this instruction AND we haven't already processed it
            if robots_moved > 0 and not processed_nodes.get(frozenset(adjusted_coordinates)):
                # Build a new node based on the applied movement and add it to the list to process
                # New cost is STILL just +1, because the total cost is the NUMBER OF INSTRUCTIONS, not total movement of robots!
                new_cost_from_start = current_node.total_cost_from_start + 1
                movement_direction = ['U', 'D', 'R', 'L'][idx]
                movement_from_parent = (movement_direction, current_coords)
                # Calculate estimated remaining cost to goal (to make this A*)
                estimated_new_distance_to_goal = get_remaining_cost_for_unified_coords(region, adjusted_coordinates, shelters_available)
                new_node = UnifiedPathfindingNode(adjusted_coordinates, movement_from_parent, new_cost_from_start, estimated_new_distance_to_goal)
                unprocessed_nodes.setdefault(new_node.estimated_total_distance_to_goal, set[UnifiedPathfindingNode]())
                unprocessed_nodes.get(new_node.estimated_total_distance_to_goal, set()).add(new_node)
    raise ValueError('Unable to find path to Shelter for all robots!')


def get_unified_path_to_node(processed_nodes: unified_processed_nodes_dict, node: UnifiedPathfindingNode) -> str:
    movement_string = ''
    current_node = node
    while current_node.parent_movement_and_coords is not None:
        movement_string += current_node.parent_movement_and_coords[0]
        next_node_coords = current_node.parent_movement_and_coords[1]
        current_node = processed_nodes.get(frozenset(next_node_coords))
        if current_node is None:
            print(f'Could not find next node {next_node_coords} in list of processed nodes: {processed_nodes}')
            raise ValueError('Could not find next node in list of processed nodes')
    # Reverse the movement string, since we built it from goal to start
    return movement_string[::-1]

def is_valid_movement_location(coords: coords_type, region: region_type) -> bool:
    if not coords_within_region(coords, region):
        return False
    return region[coords[0]][coords[1]] != '#'

def find_goal_for_coordinate(coords: coords_type, all_goals: set[coords_type]):
    closest_goal = (0, 99999999999999999)
    for goal in all_goals:
        if goal[1] >= coords[1] and goal[1] < closest_goal[1]:
            closest_goal = goal
    if closest_goal[1] == 99999999999999999:
        raise ValueError('Could not find closes goal')
    return closest_goal

def distance_between_coords(a: coords_type, b: coords_type) -> int:
    row_dist = abs(a[0] - b[0])
    col_dist = abs(a[1] - b[1])
    return row_dist + col_dist

def get_remaining_cost_for_unified_coords(region: region_type, coords: unified_coords_type, goals: set[coords_type]):
    global distance_from_coords_to_goal
    max_distance_to_goal = 0
    for coord in coords:
        # First check and see if we've ALREADY calculated the proper goal and distance to that goal from here (since it never changes)
        distance_to_closest_goal = distance_from_coords_to_goal.get(coord)
        if distance_to_closest_goal == None:
            # If not, calculate it using more basic pathfinding from part 1!
            # Calculate exact distance from here to the goal and put it in the cache so we never have to calculate it again
            path_to_closest_goal = part_1_dijkstra_find_shortest_path_from_coord_to_goal(region, coord)
            distance_to_closest_goal = len(path_to_closest_goal)
            distance_from_coords_to_goal.setdefault(coord, distance_to_closest_goal)
        max_distance_to_goal = max(max_distance_to_goal, distance_to_closest_goal)
            

    # Note: We use the MAX distance of an individual robot to the target goal, rather than the SUM, because
    #       all robots move with each instruction, so the total distance to the goal is the number of INSTRUCTIONS
    #       it would take to move the FARTHEST robot to its goal
    return max_distance_to_goal

    # Note: Use the MAX distance of an individual robot to the target goal, rather than the SUM, because
    #       all robots move with each instruction, so (assuming NO obstacles are hit by ANY robots), the
    #       distance to the goal is the number of INSTRUCTIONS it would take to move the FARTHEST robot to its goal

def part_2():
    shortest_region_solutions: list[int] = []
    for idx, region in enumerate(regions):
        region_timer = aaw_utils.PerformanceTimer()
        shortest_path: str = pathfind_unified_movement_in_region(region)
        print(f'\t\t= REGION {idx + 1} =')
        print(f'\t\t\tUNIFIED PATH ({len(shortest_path):3d}): {shortest_path}')
        shortest_region_solutions.append(len(shortest_path))
        region_timer.checkpoint(f'\tFinished')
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
    part_2()
    timer.checkpoint('Part 02')

    timer.total()