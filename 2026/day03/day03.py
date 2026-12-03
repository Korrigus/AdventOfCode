from pathlib import Path
import time

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

def is_grid_aligned_tree_square(lines: list[str], x: int, y: int, delta: int):
    upper_left = lines[y][x]
    upper_right = lines[y][x+delta]
    lower_left = lines[y+delta][x]
    lower_right = lines[y+delta][x+delta]
    return all(item == '#' for item in [upper_left, upper_right, lower_left, lower_right])

# Plan: Start with squares of size 2 and "shift" the square across every space
#       of the tree map, checking if that square contains trees at all four corners
def count_grid_aligned_tree_squares(lines: list[str]):
    total_tree_squares = 0
    line_length = len(lines[0])
    # Sweep across square sizes
    for size in range(1, line_length):
        # Sweep the "upper left" corner across the grid and check if a square of the current size exists based on that starting point
        for x in range(0, line_length - size):
            for y in range(0, len(lines) - size):
                if (is_grid_aligned_tree_square(lines, x, y, size)):
                    total_tree_squares += 1
    return total_tree_squares

""" 
Plan: 
    - Start with a square size of 2 and increase line length
    - As we move the 'upper-left' corner position across each line, also check all valid 'rotated' corner-coordinates based on far into the line we are
         - e.g. if we are at position 2 in the line (.#...), we could "rotate" the square clockwise one space (but cannot rotate more than that or one corner would be out of the grid)

Optimization: Filter out-of-bounds squares out pre-emptively by using smarter range-looping based on x-coordiante and square-size
    BEFORE checked 65405200 squares in ~45s
    AFTER  checked 32936190 squares in ~ 3.4s
"""
def count_all_tree_squares(lines: list[str]):
    total_tree_squares = 0
    total_squares_checked = 0
    grid_width = len(lines[0])
    grid_height = len(lines)
    for size in range(1, grid_width):
        # We never have to sweep across the bottom line because they cannot be the upper corners of any valid square
        for y in range(0, grid_height-size):
            # We never have to check the right-most character of a line as it cannot be the upper-left corner of any square rotated <90 degrees
            for x in range(0, grid_width-1):
                # Iterate through all valid rotations for this square at this upper-left corner
                # Minimum rotation is based on how close to the RIGHT side of the grid we are, and how big the square is
                # Maximum rotation is based on how close to the LEFT side of the grid we are, and never more than square-size - 1 (because we never want to be >= 90 degress of rotation)
                minimum_rotation = max(0, (x+1) - grid_width + size)
                maximum_rotation = min(x+1, size)
                for rotation in range(minimum_rotation, maximum_rotation):
                    total_squares_checked += 1
                    if (is_rotated_tree_square(lines, x, y, size, rotation)):
                        total_tree_squares += 1
    print(f'\t\tChecked {total_squares_checked} squares')
    return total_tree_squares

# Given a 'side length' and a rotation amount, determines where the 'corners' should be and checks those spots
# Short-circuits as soon as a non-tree character is found at any corner
def is_rotated_tree_square(lines: list[str], x: int, y: int, delta: int, rotation: int):
    upper_left = lines[y][x]
    if upper_left != '#':
        return False
    # Upper-right corner moves DOWN and LEFT by rotation
    ur_x = x + delta - rotation
    ur_y = y + rotation
    upper_right = lines[ur_y][ur_x]
    if upper_right != '#':
        return False
    # Lower-left corner moves UP AND LEFT by rotation
    ll_x = x - rotation
    ll_y = y + delta - rotation
    lower_left = lines[ll_y][ll_x]
    if lower_left != '#':
        return False
    # Lower-right corner moves LEFT ONLY by TWICE rotation
    lr_x = x + delta - (rotation * 2)
    lr_y = y + delta
    lower_right = lines[lr_y][lr_x]
    if lower_right != '#':
        return False

    return True


if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 03 ===')
    script_dir = Path(__file__).resolve().parent
    tree_map = read_file(f"{script_dir}/input.txt")
#     tree_map = list(str(item) for item in """
# #######
# #######
# #######
# #######
# #######
# #######
# #######
# """.lstrip('\r\n').splitlines())
    print('\t=== PART 01 ===')
    print(f'\t\tTotal Squares: {count_grid_aligned_tree_squares(tree_map)}')
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    print(f'\t\tTotal Squares: {count_all_tree_squares(tree_map)}')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')