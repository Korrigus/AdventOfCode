from pathlib import Path
import aaw_utils

'''
INITIAL THOUGHTS:
    Naive way is just to iterate through rows/columns and check each one to see if we can figure it out, until we can't do anything for one full pass
        Idea: Keep a dict of damaged grid locations and iterate through that, to avoid checking spots that aren't damaged

    Check corners first immediately to see if we can set them to appropriate trace, since they can only be one valid trace if no obstructed
    If a damaged trace has 2 KNOWN, CONNECTING TRACE neighbors, we can determine the trace
    If a damaged trace otherwise has 3 KNOWN neighbors (including obstructions / off-grid spots), we can determine the trace  
    
    If I can keep a list of "damaged locations that have 2+ undamaged locations adjacent", then I can just iterate through those and
    add/remove as necessary until there are none left to process

    Process:
        Started with a simple 2D grid of characters for the mainboard
        Started processing and sorting initial traces into "those with 2+ neighbors" and "those with 0/1 neighbors"
        Realized I could just store the neighbor information alongside each trace in the 2D grid -- it's now a 2D grid of "this trace plus neighboring traces"?

        PUMP THE BRAKES
            Just do a naive solution first by iterating across whole grid repeatedly and checking each space to see if it's determinable until we get a whole iteration of no changes
            Work out a faster solution that uses dicts and only scans the whole grid once later, if that's what Part 2 needs

PART 02 THOUGHTS:
    First thought is that sets of connected points will come into play, and the idea is to formulate a solution that results in one single set of 
    connected points (one circuit) rather than multiple sets of connected points (multiple circuits)

    Observations:
        Every closed circuit MUST have at least of each 'corner' trace
        The full-grid circuit MUST include all four corners

    Theory: For each undetermined spot that has ONE connected neighbor AND one unconnected neighbor (e.g. two possible values for the trace), check and see if either
            one of those values would FORCE a closed loop of points that is less than the length of the total non-obstructed points on the grid. If one of them does, the
            other MUST allow for a full-grid closed loop, so set it to that one

            Use both this new circuit-based determination AND the straightforward one from part 1 to build the whole grid
    OMG it worked.

POSSIBLE OPTIMIZATIONS:
    - Make the code less gross and not written by my 2AM brain, lmao
    - Could just keep a list / set of all undetermined traces "to process" so we don't iterate over determined ones constantly
    - When a trace is determined, could immediately check the undetermined neighbors of that spot to "follow" a chain as far as possible before continue to process "random" spots?
'''

type coords = tuple[int, int]
# Key is UP/LEFT/DOWN/RIGHT, Value is char at that spot
type neighbors_dict = dict[str, str]

# These are dicts of dicts, allowing us to look up a trace at a specific coordinate and know what its neighbors are easily
traces_with_2_plus_known_neighbors: dict[coords, neighbors_dict] = dict()
traces_with_less_than_2_known_neighbors: dict[coords, neighbors_dict] = dict()

# 2D array representing the current mainboard
mainboard: list[list[str]] = []

def read_file(filename: str):
    lines = Path(filename).read_text(encoding="utf-8").splitlines()
    return [list(item) for item in lines]

def get_position_factor(row: int, column: int) -> int:
    return 1 + row + (column * 1000)

def get_base_print_time(char: str) -> int:
    match char:
        case '|': return 2
        case '-': return 3
        case 'F': return 5
        case '7': return 7
        case 'L': return 11
        case 'J': return 13
        case '#' | '.': return 0
        case _: raise ValueError('Cannot get print time for unknown character: ' + char)

def get_mainboard_print_time():
    # global mainboard
    # # Should output 50104
    # mainboard = [
    #     'F-7',
    #     '|#|',
    #     'L-J'
    # ]
    total_print_time = 0
    for row_idx, row in enumerate(mainboard):
        for col_idx, char in enumerate(row):
            if char == '.':
                continue
            position_factor = get_position_factor(row_idx, col_idx)
            base_print_time = get_base_print_time(char)
            total_print_time += base_print_time * position_factor
    return total_print_time

def print_mainboard():
    print('\t\tMAINBOARD:')
    for row in mainboard:
        print(f'\t\t\t{"".join(row)}')

def get_adjacent_traces(row: int, col: int) -> neighbors_dict:
    neighbors: dict[str, str] = dict()
    for coord, dict_key in (((row-1, col), 'UP'), ((row+1, col), 'DOWN'), ((row, col-1), 'LEFT'), ((row, col+1), 'RIGHT')):
        adjusted_row = coord[0]
        adjusted_col = coord[1]
        # Skip adjacent locations that are off the board
        if 0 <= adjusted_row < len(mainboard) and 0 <= adjusted_col < len(mainboard[0]):
            neighbors.setdefault(dict_key, mainboard[adjusted_row][adjusted_col])
        else:
            # neighbors.setdefault(dict_key, None)
            continue
    return neighbors

def get_character_for_connection_directions(connections: set[str]):
    match connections:
        case s if s == {'UP', 'LEFT'}:
            return 'J'
        case s if s == {'UP', 'RIGHT'}:
            return 'L'
        case s if s == {'UP', 'DOWN'}:
            return '|'
        case s if s == {'LEFT', 'RIGHT'}:
            return '-'
        case s if s == {'DOWN', 'LEFT'}:
            return '7'
        case s if s == {'DOWN', 'RIGHT'}:
            return 'F'
        case _:
            return '.'

def determine_trace(row: int, col: int) -> str:
    neighbors_dict = get_adjacent_traces(row, col)
    up = neighbors_dict.get('UP')
    left = neighbors_dict.get('LEFT')
    down = neighbors_dict.get('DOWN')
    right = neighbors_dict.get('RIGHT')
    
    possible_connections = {'UP', 'LEFT', 'DOWN', 'RIGHT'}
    known_connections = set[str]()

    # TODO Improve performance by stopping at 2 connections and just make this return "is this determinable" (or the determined character)?
    num_unconnected_neighbors = 0 # TODO Remove if unused
    if up in ['|', 'F', '7']:
        known_connections.add('UP')
    elif up != '.':
        num_unconnected_neighbors += 1
        possible_connections.remove('UP')

    if left in ['-', 'L', 'F']:
        known_connections.add('LEFT')
    elif left != '.':
        num_unconnected_neighbors += 1
        possible_connections.remove('LEFT')

    if down in ['|', 'J', 'L']:
        known_connections.add('DOWN')
    elif down != '.':
        num_unconnected_neighbors += 1
        possible_connections.remove('DOWN')

    if right in ['-', 'J', '7']:
        known_connections.add('RIGHT')
    elif right != '.':
        num_unconnected_neighbors += 1
        possible_connections.remove('RIGHT')

    # print(f'CHECKING IF ({col},{row}) IS DETERMINABLE BASED ON NEIGHBORS: {neighbors_dict}')
    # print(f'\tKNOWN_CONNECTED: {len(known_connections)}: {known_connections}')
    # print(f'\tNUM_NOT_CONNECTED: {num_unconnected_neighbors}')
    # print(f'\tPOSSIBLE CONNECTIONS: {possible_connections}')

    if len(known_connections) > 2:
        print_mainboard()
        raise ValueError('Should not be able to have 3+ connected neighbors!')
    if num_unconnected_neighbors > 2:
        print_mainboard()
        raise ValueError('Should not be able to have 3+ known unconnected neighbors!')
    if len(possible_connections) < 2:
        print_mainboard()
        raise ValueError('Should not be able to have less than two possible connections')

    if len(known_connections) == 2:
        return get_character_for_connection_directions(known_connections)
    else:
        return get_character_for_connection_directions(possible_connections)

def process_mainboard_naive():
    rows = len(mainboard)
    cols = len(mainboard[0])
    # Check corners first and set if possible
    if mainboard[0][0] == '.':
        mainboard[0][0] = 'F'
    if mainboard[rows-1][0] == '.':
        mainboard[rows-1][0] = 'L'
    if mainboard[0][cols-1] == '.':
        mainboard[0][cols-1] = '7'
    if mainboard[rows-1][cols-1] == '.':
        mainboard[rows-1][cols-1] = 'J'

    # Repeatedly process all spaces in the grid until we haven't changed anything
    board_updated = True
    while board_updated:
        board_updated = False
        for c in range(cols):
            for r in range(rows):
                current_char = mainboard[r][c]
                if current_char != '.':
                    continue
                new_char = determine_trace(r, c)
                if current_char == new_char:
                    continue
                # print(f'\t{new_char}')
                mainboard[r][c] = new_char
                board_updated = True

# ===== PART 02 ======
def apply_direction_to_coords(dir: str, row: int, col: int) -> tuple[int, int]:
    if dir == 'UP':
        return (row-1, col)
    elif dir == 'DOWN':
        return (row+1, col)
    elif dir == 'LEFT':
        return (row, col-1)
    elif dir == 'RIGHT':
        return (row, col+1)
    else:
        raise ValueError('Invalid direction: ' + dir)

VALID_CONNECTIONS = {
    'UP': ['|', 'F', '7'],
    'LEFT': ['-', 'L', 'F'],
    'DOWN': ['|', 'J', 'L'],
    'RIGHT': ['-', 'J', '7']
}
def determine_circuit_trace(row: int, col: int) -> str:
    neighbors_dict = get_adjacent_traces(row, col)
    up = neighbors_dict.get('UP')
    left = neighbors_dict.get('LEFT')
    down = neighbors_dict.get('DOWN')
    right = neighbors_dict.get('RIGHT')
    
    spots_to_check = {'UP', 'LEFT', 'DOWN', 'RIGHT'}
    known_connections = set[str]()
    known_disconnectionons = set[str]()

    if up in VALID_CONNECTIONS['UP']:
        known_connections.add('UP')
        spots_to_check.remove('UP')
    elif up != '.':
        known_disconnectionons.add('UP')
        spots_to_check.remove('UP')

    if left in VALID_CONNECTIONS['LEFT']:
        known_connections.add('LEFT')
        spots_to_check.remove('LEFT')
    elif left != '.':
        known_disconnectionons.add('LEFT')
        spots_to_check.remove('LEFT')

    if down in VALID_CONNECTIONS['DOWN']:
        known_connections.add('DOWN')
        spots_to_check.remove('DOWN')
    elif down != '.':
        known_disconnectionons.add('DOWN')
        spots_to_check.remove('DOWN')

    if right in VALID_CONNECTIONS['RIGHT']:
        known_connections.add('RIGHT')
        spots_to_check.remove('RIGHT')
    elif right != '.':
        known_disconnectionons.add('RIGHT')
        spots_to_check.remove('RIGHT')

    if len(known_connections) > 2:
        print_mainboard()
        raise ValueError('Should not be able to have 3+ connected neighbors!')
    if len(known_disconnectionons) > 2:
        print_mainboard()
        raise ValueError('Should not be able to have 3+ known unconnected neighbors!')

    # Determine whether either of the possible new connection spots would form a closed circuit when paired with this spot
    # (i.e. we MUST be connecting to ANOTHER circuit, we cannot be reconnect to this same circuit we are already trying to add to)
    this_circuit = get_set_of_coords_in_circuit((row, col))
    this_circuit.remove((row, col)) # Remove 'this spot' form the circuit so we don't always return true -- we only want to detect other spots
    neighbors_not_forming_closed_circuit = {apply_direction_to_coords(item, row, col) for item in spots_to_check}
    for dir in spots_to_check:
        coords = apply_direction_to_coords(dir, row, col)
        for direction_to_check_for_closed_circuit in ['UP', 'DOWN', 'LEFT', 'RIGHT']:
            c = apply_direction_to_coords(direction_to_check_for_closed_circuit, coords[0], coords[1])
            if c in this_circuit and is_connected_to_coords(c, coords):
                neighbors_not_forming_closed_circuit.remove(coords)
                break

    if len(neighbors_not_forming_closed_circuit) == 1:
        # Determine the char it MUST be based on the existing connected direction and the new required connected direction
        required_connections = known_connections.union({get_direction_from_a_to_b((row, col), neighbors_not_forming_closed_circuit.pop())})
        return get_character_for_connection_directions(required_connections)
    else:
        return '.'

def get_direction_from_a_to_b(a: coords, b: coords):
    if a[0] == b[0] - 1:
        return 'DOWN'
    elif a[0] == b[0] + 1:
        return 'UP'
    
    if a[1] == b[1] - 1:
        return 'RIGHT'
    elif a[1] == b[1] + 1:
        return 'LEFT'

    raise ValueError('Could not determine direction from a to b', a, b)

def is_connected_to_coords(other: coords, this: coords):
    other_char = mainboard[other[0]][other[1]]
    if other[0] == this[0] - 1:
        return other_char in VALID_CONNECTIONS['UP']
    elif other[0] == this[0] + 1:
        return other_char in VALID_CONNECTIONS['DOWN']
    elif other[1] == this[1] - 1:
        return other_char in VALID_CONNECTIONS['LEFT']
    elif other[1] == this[1] + 1:
        return other_char in VALID_CONNECTIONS['RIGHT']
    print(f'Could not determine if other coords connect to this coord: {other}, {this}')
    raise ValueError('Could not determine if other coords connect to this coord')

# Method to 'trace' a circuit starting at the given coordinates and find all row,col coordinates within it, returning the set of those coordinates
def get_set_of_coords_in_circuit(input_trace_coords: coords) -> set[coords]:
    left_to_process = {input_trace_coords}
    circuit_coords = set[coords]()

    # For each coord (starting with input coord):
    #   - Add it to the set of coords in this circuit
    #   - Determine if any neighbors are connected
    #       - Add them to the queue for running this same logic
    while left_to_process:
        processing = left_to_process.pop()
        circuit_coords.add(processing)
        neighbors_dict = get_adjacent_traces(processing[0], processing[1])
        for k,v in neighbors_dict.items():
            neighbor_coords = apply_direction_to_coords(k, processing[0], processing[1])
            if neighbor_coords not in circuit_coords and v in VALID_CONNECTIONS[k]:
                left_to_process.add(neighbor_coords)

    return circuit_coords

def process_mainboard_part_2():
    # Assuming we've already processed the mainboard in part 1 to figure out initial simple traces
    total_unobstructed_spots = 0
    rows = len(mainboard)
    cols = len(mainboard[0])

    # Count unobstructed spots so we can determine if a set of points is full-grid
    for c in range(cols):
        for r in range(rows):
            current_char = mainboard[r][c]
            if current_char != '#':
                total_unobstructed_spots += 1
    
    for c in range(cols):
        for r in range(rows):
            current_char = mainboard[r][c]
            if current_char != '#':
                total_unobstructed_spots += 1

    # Repeatedly process all spaces in the grid until we haven't changed anything
    board_updated = True
    while board_updated:
        board_updated = False
        for c in range(cols):
            for r in range(rows):
                current_char = mainboard[r][c]
                if current_char != '.':
                    continue
                new_char = determine_circuit_trace(r, c)
                if current_char == new_char:
                    # Fallback to part 01 as well, so we can 'bounce back and forth' between the two algorithms
                    new_char = determine_trace(r, c)
                    if current_char == new_char:
                        continue
                mainboard[r][c] = new_char
                board_updated = True

    print(f'\t\tDONE WITH PROCESSING')
    print(f'\t\tNUM TRACES IN CIRCUIT TOP-LEFT IS IN: {len(get_set_of_coords_in_circuit((0, 0)))}')
    print(f'\t\tTOTAL UNOBSTRUCTED SPOTS: {total_unobstructed_spots}')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 09: Peaceful Parlor ===')
    script_dir = Path(__file__).resolve().parent
    mainboard = read_file(f"{script_dir}/input.txt")
    # mainboard = read_file(f"{script_dir}/sample_input.txt")
    # mainboard = read_file(f"{script_dir}/sample_input_2.txt")

    print('\t=== PART 01 ===')
    process_mainboard_naive()
    print_mainboard()
    print(f'\t\tTOTAL PRINT TIME: {get_mainboard_print_time()}')
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    process_mainboard_part_2()
    print_mainboard()
    print(f'\t\tTOTAL PRINT TIME: {get_mainboard_print_time()}')
    timer.checkpoint('Part 02')

    timer.total()