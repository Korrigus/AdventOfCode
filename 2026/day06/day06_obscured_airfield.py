from pathlib import Path
import time

"""
INITIAL THOUGHTS:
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
"""

# TODO Edit this to read the input file properly
def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 06: Obscured Airfield ===')
    script_dir = Path(__file__).resolve().parent
    lines = read_file(f"{script_dir}/input.txt")
    lines = read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    # TODO Do stuff
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')