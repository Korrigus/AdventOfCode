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
'''

type coords = tuple[int, int]
# Key is UP/LEFT/DOWN/RIGHT, Value is char at that spot
type neighbors_dict = dict[str, str]

# These are dicts of dicts, allowing us to look up a trace at a specific coordinate and know what its neighbors are easily
traces_with_2_plus_known_neighbors: dict[coords, neighbors_dict] = dict()
traces_with_less_than_2_known_neighbors: dict[coords, neighbors_dict] = dict()

# TODO Can I make this a 2D grid of "char at this spot and (either num known connecting neighbors OR full neighbor dict)"", 
#      so all I have to do is keep sets of COORDINATES for determinable traces (see notes.txt) and update info for all neighbors when one is determined?
# 2D array representing the current mainboard
mainboard: list[list[str]] = []
determinable_traces: dict[coords, neighbors_dict] = {}
undeterminable_traces: dict[coords, neighbors_dict] = {}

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

# TODO Update this
# def determine_trace(neighbors_dict: neighbors_dict) -> int:
#     adjacent_spaces = ['UP', 'LEFT', 'DOWN', 'RIGHT']
#     adjacent_traces: list[str | None] = [neighbors_dict.get(k) for k in adjacent_spaces]
#     return len(list(v for v in adjacent_traces if v != '.'))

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

# # TODO FIX UP
# def process_mainboard():
#     rows = len(mainboard)
#     cols = len(mainboard[0])
#     # Check corners first and set if possible
#     # TODO Need to worry about obstructions next to the corners?
#     if mainboard[0][0] == '.':
#         mainboard[0][0] = 'F'
#     if mainboard[rows-1][0] == '.':
#         mainboard[rows-1][0] = 'L'
#     if mainboard[0][cols-1] == '.':
#         mainboard[0][cols-1] = '7'
#     if mainboard[rows-1][cols-1] == '.':
#         mainboard[rows-1][cols-1] = 'J'

#     # Process all spaces and sort them into 2 dicts, keyed by coordinate:
#     #   one for traces we already know we can determine
#     #   one for traces we cannot determine yet
#     for c in range(cols):
#         for r in range(rows):
#             if mainboard[r][c] != '.':
#                 continue
#             # Get dict of all adjacent spaces
#             neighbors = get_adjacent_traces(r, c)
#             known_neighbors = determine_trace(r, c)
#             if known_neighbors < 2:
#                 if (r, c) in traces_with_less_than_2_known_neighbors.keys():
#                     raise ValueError('Tried to process location twice: (' + str(r) + ',' + str(c) + ')')
#                 traces_with_less_than_2_known_neighbors.setdefault((r, c), neighbors)
#             else:
#                 if (r, c) in traces_with_2_plus_known_neighbors.keys():
#                     raise ValueError('Tried to process location twice: (' + str(r) + ',' + str(c) + ')')
#                 traces_with_2_plus_known_neighbors.setdefault((r, c), neighbors)
#                 print(f'2+ NEIGHBORS at ({c},{r}): {neighbors}')

#     # TODO Iterate through the dict of determinable traces and:
#     #       - Determine what trace it must be
#     #       - Update all neighboring spaces to have correct neighbor info # TODO DOES THIS NEED TO BE DONE? THIS IS UNNECESSARY
#     #       - Check if neighboring spaces are now determinable, and move them to the determinable dict if they are




if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 09: Peaceful Parlor ===')
    script_dir = Path(__file__).resolve().parent
    mainboard = read_file(f"{script_dir}/input.txt")
    # mainboard = read_file(f"{script_dir}/sample_input.txt")
    # mainboard = read_file(f"{script_dir}/sample_input_2.txt")

    print('\t=== PART 01 ===')
    # print_mainboard()
    process_mainboard_naive()
    print_mainboard()
    # print(f'\tDETERMINED (1, 0): {determine_trace(0, 1)}')
    # print(f'\tDETERMINED (4, 0): {determine_trace(0, 4)}')
    # print(f'\tDETERMINED (4, 5): {determine_trace(5, 4)}')
    print(f'\t\tTOTAL PRINT TIME: {get_mainboard_print_time()}')
    timer.checkpoint('Part 01')

    # test = get_adjacent_traces(0, 1)
    # print(test)
    # # print(can_determine_trace(test))
    # print(f'NUM 2+ NEIGHTBORS: {len(traces_with_2_plus_known_neighbors)}')
    # print(f'NUM 0/1 NEIGHTBORS: {len(traces_with_less_than_2_known_neighbors)}')
    # print(f'TOTAL LEFT TO PROCESS: {len(traces_with_less_than_2_known_neighbors) + len(traces_with_2_plus_known_neighbors)}')
    # print(f'TOTAL ON GRID: {len(mainboard) * len(mainboard[0])}')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()