from pathlib import Path
import time
import math

"""
INITIAL THOUGHTS AT PART 1:
    Lines are not in any specific ordering
    Easy enough to build a set/dict of "number of connections for this light ID
    IDs with two connections are corners, three connections are edges, four are interior
    Plan:
        - Build sets of IDs with 2 / 3 / 4 connections and calcluate grid size based on counts
        - Build the "edges" of the grid first
            - Pick an arbitrary corner to poplate the top-left with
            - Use that light ID to "look up" what lights can go to next to it (along the edges) from the 3-connection sets, repeating until reaching the next corner
        - Build the "inside" of the grid line by line
            - Fill in the "inside" of the grid left->right, top->bottom similar to above
                - The top-left spot will ALWAYS have at least two connections, so we can find what light ID has BOTH of those connections, because the ONLY ones that will are the missing ID OR the one we've already filled out (up 1, left 1)

    Assuming Part 02 will make it so that all lights are not necessarily connected?
        - Could just pick the least-linked light and start building a "tree", assuming it is the top-left corner of the grid
            - Build out the grid assuming all connections go "to the right", and any time adding a node there would run off the grid, shove
        NOTE TO FUTURE SELF: DON'T OVERTHINK AHEAD, LMAO

THEORY FOR PART 2:
    Could just try building all 8 grids (1 for each possible starting corner, 2 per corner for which edge-node is used to fill the top row)?
    Could pre-place lights 1,2,3 and adjust algorithm to account for spots that are already filled... But we don't know if the top-left corner is good in that case
    Could Rotate/Mirror the grid until one of the lights matches up?

"""

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

def build_light_grid_part_1(lines: list[str]):
    # === Loop through lines and build 'connection sets' ===
    connections_by_light_id: dict[int, set[int]] = {}
    for line in lines:
        parts = line.split('-')
        left_id = int(parts[0])
        right_ids = [int(item) for item in parts[1].split(',')]

        # Handle straightforward left -> right association
        connections_by_light_id.setdefault(left_id, set()).update(right_ids)

        # Handle the right -> implicit associations
        for id in right_ids:
            connections_by_light_id.setdefault(id, set()).add(left_id)

    corners = set(item[0] for item in connections_by_light_id.items() if len(item[1]) == 2)
    placed_lights: set[int] = set()

    # === Calculate grid size ===
    grid_size = math.sqrt(len(connections_by_light_id))
    if not grid_size.is_integer():
        raise ValueError(f'Got a decimal grid size: {grid_size}')
    grid_size = int(grid_size)
    if not grid_size % 2 == 1:
        raise ValueError(f'Grid does not have a finite "middle" space')
    print(f'\t\tGRID SIZE: {grid_size}x{grid_size}')

    grid: list[list[int]] = [[0 for _ in range(grid_size)] for _ in range(grid_size)]

    # Build top edge
    current_node = (corners-placed_lights).pop()
    grid[0][0] = current_node
    placed_lights.add(current_node)
    for c in range(1, grid_size):
        # possible nodes should only have two unplaced connections (corner at end should only have 1)
        required_connections = 2 if c < grid_size - 1 else 1
        next_lights = [item for item in connections_by_light_id[current_node] - placed_lights 
                        if len(connections_by_light_id[item] - placed_lights) == required_connections
                        # possible nodes should NOT be interior pieces
                        and len(connections_by_light_id[item]) < 4]
        # Pick one to put next to the corner arbitrarily
        current_node = next_lights[0]
        grid[0][c] = current_node
        placed_lights.add(current_node)

    # Build left edge
    current_node = grid[0][0]
    for r in range(1, grid_size):
        # possible nodes should only have two unplaced connections (corner at end should only have 1)
        required_connections = 2 if r < grid_size - 1 else 1
        next_lights = [item for item in connections_by_light_id[current_node] - placed_lights
                            if len(connections_by_light_id[item] - placed_lights) == required_connections
                            # possible nodes should NOT be interior pieces
                            and len(connections_by_light_id[item]) < 4]
        # Pick one to put next to the corner arbitrarily
        current_node = next_lights[0]
        grid[r][0] = current_node
        placed_lights.add(current_node)

    # Fill out remainder of grid now that we always have two known connecting nodes
    for r in range(1, grid_size):
        for c in range(1, grid_size):
            current_node = grid[r][c]
            candidates = [id for id, connections in connections_by_light_id.items() if 
                            id not in placed_lights and
                            grid[r-1][c] in connections and
                            grid[r][c-1] in connections]
            placed_light = candidates[0]
            grid[r][c] = placed_light
            placed_lights.add(placed_light)

    # Print grid and middle node
    print_grid(grid)

    # === PART 2 - FIND CORRECT ORIENTATION ===
    def add_coords(first: tuple[int, ...], second: tuple[int, ...]):
        return tuple(a + b for a,b in zip(first, second))
    def subtract_coords(first: tuple[int, int], second: tuple[int, int]):
        return tuple(a - b for a,b in zip(first, second))
    # Sample
    # desired_1_coords = (11, 20)
    # desired_2_coords = (10, 22)
    # desired_3_coords = (12, 20)
    # Part 2 Answer
    desired_1_coords = (47, 30)
    desired_2_coords = (29, 59)
    desired_3_coords = (56, 35)
    # Get offsets of desired 2/3 coordinates from coordinate 1
    desired_offset_1_2 = subtract_coords(desired_2_coords, desired_1_coords)
    desired_offset_1_3 = subtract_coords(desired_3_coords, desired_1_coords)
    print(f'\t\tDESIRED 1-2 OFFSET: {desired_offset_1_2}')
    print(f'\t\tDESIRED 1-3 OFFSET: {desired_offset_1_3}')
        
    # Iterate through all 8 possible grid orientations, checking to see if lights 1, 2, and 3 are correct relative to each other,
    # Then use that orientation to determine the offset from 0 of the whole grid
    # Then use that offset to find the coordinates of the target light
    # TODO This could still give the wrong orientation if all three are, for example, in a diagonal line along the middle axis
    for f in range(0, 2):
        for r in range(0, 4):
            # Check for correct orientation
            coords_1 = get_coords_of_light_with_id(1, grid)
            coords_2 = get_coords_of_light_with_id(2, grid)
            coords_3 = get_coords_of_light_with_id(3, grid)
            offset_1_2 = subtract_coords(coords_2, coords_1)
            offset_1_3 = subtract_coords(coords_3, coords_1)
            if offset_1_2 == desired_offset_1_2 and offset_1_3 == desired_offset_1_3:
                # print(f'\t\t1-2 OFFSET: {offset_1_2}')
                # print(f'\t\t1-3 OFFSET: {offset_1_3}')
                print(f'\t\tROTATED {r} TIMES AND FLIPPED {f} TIMES: {coords_1}')
                offset_from_0 = subtract_coords(desired_1_coords, coords_1)
                print(f'\t\tOFFSET FROM 0: {offset_from_0}')
                # print(f'\t\tOFFSET 1 COORDS: {add_coords(coords_1, offset_from_0)}')
                # print(f'\t\tOFFSET 2 COORDS: {add_coords(coords_2, offset_from_0)}')
                # print(f'\t\tOFFSET 3 COORDS: {add_coords(coords_3, offset_from_0)}')
                coords_target = get_coords_of_light_with_id(2026, grid)
                print(f'\t\tOFFSET TARGET COORDS: {add_coords(coords_target, offset_from_0)}')
                break
            # Rotate grid 90 degrees by transposing the matrix (swap rows/columns) and reversing the rows
            grid = [list(col) for col in zip(*grid[::-1])]
        # Flip grid horizontally by stepping through it backwards
        grid = [row[::-1] for row in grid]

def get_coords_of_light_with_id(id: int, grid: list[list[int]]):
    grid_size = len(grid[0])
    id_1_row = -1
    id_1_column = -1
    for c in range(0, grid_size):
        for r in range(0, grid_size):
            if grid[r][c] == id:
                id_1_row = r
                id_1_column = c
                break
    return (id_1_row, id_1_column)

def print_grid(grid: list[list[int]]):
    padding = 4
    for index, row in enumerate(grid):
        print("\t\t" + "--".join([str(item).ljust(padding, "-") for item in row[:-1]]) + "--" + str(row[-1]))
        if index != len(grid) - 1:
            print("\t\t" + ("| " + " "*padding) * (len(row)-1) + "|")
    middle_index = len(grid[0]) // 2
    print(f'\t\tMIDDLE LIGHT: {grid[middle_index][middle_index]}')

if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 06: Obscured Airfield ===')
    script_dir = Path(__file__).resolve().parent
    # lines = read_file(f"{script_dir}/sample_input.txt")
    # lines = read_file(f"{script_dir}/sample_input_5x5.txt")
    lines = read_file(f"{script_dir}/input.txt")

    print('\t=== PART 01 ===')
    build_light_grid_part_1(lines)
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')