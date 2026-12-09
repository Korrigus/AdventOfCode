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
def num_known_adjacent_neighbors(neighbors_dict: neighbors_dict) -> int:
    adjacent_spaces = ['UP', 'LEFT', 'DOWN', 'RIGHT']
    adjacent_traces: list[str | None] = [neighbors_dict.get(k) for k in adjacent_spaces]
    return len(list(v for v in adjacent_traces if v != '.'))

def process_mainboard():
    rows = len(mainboard)
    cols = len(mainboard[0])
    # Check corners first and set if possible
    # TODO Need to worry about obstructions next to the corners?
    if mainboard[0][0] == '.':
        mainboard[0][0] = 'F'
    if mainboard[rows-1][0] == '.':
        mainboard[rows-1][0] = 'L'
    if mainboard[0][cols-1] == '.':
        mainboard[0][cols-1] = '7'
    if mainboard[rows-1][cols-1] == '.':
        mainboard[rows-1][cols-1] = 'J'

    # Process all spaces and sort them into 2 dicts:
    #   one for traces with 2+ known adjacent traces (to process) 
    #   one for traces with 0 or 1 known adjacent traces (to adjust as we process and possibly insert into the to-process dict)
    for c in range(cols):
        for r in range(rows):
            if mainboard[r][c] != '.':
                continue
            # Get dict of all adjacent spaces
            neighbors = get_adjacent_traces(r, c)
            known_neighbors = num_known_adjacent_neighbors(neighbors)
            if known_neighbors < 2:
                if (r, c) in traces_with_less_than_2_known_neighbors.keys():
                    raise ValueError('Tried to process location twice: (' + str(r) + ',' + str(c) + ')')
                traces_with_less_than_2_known_neighbors.setdefault((r, c), neighbors)
            else:
                if (r, c) in traces_with_2_plus_known_neighbors.keys():
                    raise ValueError('Tried to process location twice: (' + str(r) + ',' + str(c) + ')')
                traces_with_2_plus_known_neighbors.setdefault((r, c), neighbors)
                print(f'2+ NEIGHBORS at ({c},{r}): {neighbors}')

    # TODO Iterate through the dict of traces with 2+ known CONNECTING neighbors and detremine what trace it MUST be
    # TODO Update all adjacent spaces to have the correct info



if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 09: Peaceful Parlor ===')
    script_dir = Path(__file__).resolve().parent
    # mainboard = read_file(f"{script_dir}/input.txt")
    mainboard = read_file(f"{script_dir}/sample_input.txt")

    print_mainboard()

    print('\t=== PART 01 ===')
    process_mainboard()
    print_mainboard()
    print(f'\t\tTOTAL PRINT TIME: {get_mainboard_print_time()}')
    timer.checkpoint('Part 01')

    test = get_adjacent_traces(0, 1)
    print(test)
    print(num_known_adjacent_neighbors(test))
    print(f'NUM 2+ NEIGHTBORS: {len(traces_with_2_plus_known_neighbors)}')
    print(f'NUM 0/1 NEIGHTBORS: {len(traces_with_less_than_2_known_neighbors)}')
    print(f'TOTAL LEFT TO PROCESS: {len(traces_with_less_than_2_known_neighbors) + len(traces_with_2_plus_known_neighbors)}')
    print(f'TOTAL ON GRID: {len(mainboard) * len(mainboard[0])}')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()