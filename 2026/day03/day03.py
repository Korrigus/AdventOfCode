from pathlib import Path
import math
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
For now, this WILL check squares that have corners out-of-bounds, but will simply not count them.
One possible optimization is to filter these out-of-bounds squares out pre-emptively by using smarter range-looping based on square-size
"""
def count_all_tree_squares(lines: list[str]):
    total_tree_squares = 0
    line_length = len(lines[0])
    for size in range(1, line_length):
        # We never have to sweep across the bottom line because they cannot be the upper corners of any valid square
        for y in range(0, len(lines)-size):
            # We never have to check the right-most character of a line as it cannot be the upper-left corner of any square rotated <90 degrees
            for x in range(0, line_length-1):
                # Apply rotation, but stop when we hit 90 degrees of rotation
                # Possible improvement -- smarter limiting of rotations
                # for rotation in range(max(0, x-1), min(size, x)):
                for rotation in range(0, size):
                    if (is_rotated_tree_square(lines, x, y, size, rotation)):
                        total_tree_squares += 1
    return total_tree_squares

# Given a 'side length' and a rotation amount, determines where the 'corners' should be and checks those spots
def is_rotated_tree_square(lines: list[str], x: int, y: int, delta: int, rotation: int):
    if rotation == delta:
        print()
    try:
        upper_left = lines[y][x]
        # Upper-right corner moves DOWN and LEFT by rotation
        ur_x = x + delta - rotation
        ur_y = y + rotation
        upper_right = lines[ur_y][ur_x]
        # Lower-left corner moves UP AND LEFT by rotation
        ll_x = x - rotation
        ll_y = y + delta - rotation
        lower_left = lines[ll_y][ll_x]
        # Lower-right corner moves LEFT ONLY by TWICE rotation
        lr_x = x + delta - (rotation * 2)
        lr_y = y + delta
        lower_right = lines[lr_y][lr_x]
        if any(item < 0 for item in [ur_x, ur_y, ll_x, ll_y, lr_x, lr_y]):
            # One of the corners rotated out of the grid area
            return False
        # if all(item == '#' for item in [upper_left, upper_right, lower_left, lower_right]):
        #     print(f'FOUND SQUARE AT {x}, {y} SIZE: {delta} ROTATION: {rotation}')
        #     print(f'upper_left {x} {y}')
        #     print(f'upper_right {ur_x} {ur_y}')
        #     print(f'lower_left {ll_x} {ll_y}')
        #     print(f'lower_right {lr_x} {lr_y}')
        return all(item == '#' for item in [upper_left, upper_right, lower_left, lower_right])
    except IndexError:
        # Assume out-of-bounds error means the rotated corners would be out of the grid area
        return False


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

    # Possible Optimization: 'Filter Out' rotated squares that would be out-of-bounds so we check fewer possible squares
    print('\t=== PART 02 ===')
    print(f'\t\tTotal Squares: {count_all_tree_squares(tree_map)}')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')