from pathlib import Path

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
    for size in range(1, line_length):
        # print(f'\t=== SIZE {size} ===')
        for x in range(0, line_length - size):
            for y in range(0, len(lines) - size):
                tree_square_found = is_grid_aligned_tree_square(lines, x, y, size)
                # print(f'COORDS: {x}, {y} | {is_tree_square(lines, x, y, size)}')
                if (tree_square_found):
                    total_tree_squares += 1
    return total_tree_squares

if __name__ == "__main__":
    print('=== Day 03 ===')
    script_dir = Path(__file__).resolve().parent
    tree_map = read_file(f"{script_dir}/input.txt")
#     tree_map = list(str(item) for item in """
# #####
# #####
# #####
# #####
# #####
# """.lstrip('\r\n').splitlines())
    # for line in tree_map:
    #     print(line)
    print('\t=== PART 01 ===')
    total_tree_squares = count_grid_aligned_tree_squares(tree_map)
    print(f'\t\tTotal Squares: {total_tree_squares}')