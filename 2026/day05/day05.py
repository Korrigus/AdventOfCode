from pathlib import Path
import time
import re
import itertools
import logging

logging.basicConfig(level=logging.DEBUG, format="%(message)s")

def read_file(filename: str):
    return [label[1:-1] for label in Path(filename).read_text(encoding="utf-8").rstrip('\r\n').split(' ')]

"""
INITIAL THOUGHTS:
    Getting all permutations of buttons is expensive but straightforward, just calculate all of them for length 3 and check the result of each
"""

def part_1_naive(buttons: list[str]):
    possible_results: dict[int, str] = {}
    for buttons_pressed in range(1, 4):
        permutations = list(itertools.product(buttons, repeat=buttons_pressed))
        logging.debug(f'\t\tNUM PERMUTATIONS OF LENGTH {buttons_pressed}: {len(permutations)}')
        for permutation in permutations:
            result = do_button_sequence(permutation)
            possible_results.setdefault(result, " ".join(permutation))
    # logging.debug(f'\t\t{possible_results}')
    possible_ints = possible_results.keys()
    print(f'\t\tMULTIPLIED: {sum(possible_ints)}')

def do_button_sequence(buttons: tuple[str, ...]):
    # logging.debug(f'RUNNING WITH {buttons}')
    display_string = '0'
    for button in buttons:
        # logging.debug(f'CURRENT: {display_string}')
        display_int = int(display_string)

        if button[0] == '*':
            button_int = int(button[1:])
            display_int *= button_int
        elif button[0] == '/':
            button_int = int(button[1:])
            # Integer division to throw away remainder
            display_int //= button_int
        elif '->' in button:
            parts = button.split('->')
            display_string = display_string.replace(parts[0], parts[1])
            display_int = int(display_string)
        elif button == 'oct':
            octal_string = oct(display_int)
            # Returns format 0o###, so remove first two chars
            display_string = octal_string[2:]
            display_int = int(display_string)
        elif button == 'bksp':
            if (len(display_string) > 1):
                display_string = display_string[0:-1]
                display_int = int(display_string)
        else:
            display_string += button
            display_int = int(display_string)

        display_string = str(display_int)
        # logging.debug(f'NEW: {display_string}')
    return int(display_string)


if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 05: Rhythmic Factory ===')
    script_dir = Path(__file__).resolve().parent
    buttons = read_file(f"{script_dir}/input.txt")
    # buttons = read_file(f"{script_dir}/sample_input.txt")
    logging.debug(f'BUTTONS: {buttons}')

    print('\t=== PART 01 ===')
    part_1_naive(buttons)
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')