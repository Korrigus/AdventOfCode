from pathlib import Path
import time
import itertools
import logging

logging.basicConfig(level=logging.DEBUG, format="%(message)s")

def read_file(filename: str):
    return [label[1:-1] for label in Path(filename).read_text(encoding="utf-8").rstrip('\r\n').split(' ')]

"""
INITIAL THOUGHTS:
    Getting all permutations of buttons is expensive but straightforward, just calculate all of them for length 3 and check the result of each
    It worked, but obviously would blow up in runtime for longer button presses

PART 2 THOUGHTS:
    Number of presses is no longer reliably small, so there must be a way to start at a given number and then deduce if there's a possible
    button combination for that number -- can I iterate through 0 to 9999 and use an algorithm to determine if it's possible to get that number?

    THEORY: 
        - Create a branching "tree" structure, starting at depth 0 with a single node (the initial display number of '0')
        - Fill out each new depth of the tree by doing the following to each node at the current depth:
            - Apply each button operation to it and save any results that aren't ALREADY in the tree
        - Stop when no new nodes have been added
"""

PART_1_BUTTON_SEQUENCE_LENGTH = 3

class Button:
    def __init__(self, label: str):
        self.label = label

    def press(self, current_display_string: str):
        # logging.debug(f'CURRENT: {current_display_string}')
        new_display_string = current_display_string
        new_display_int = int(new_display_string)
        if self.label[0] == '*':
            button_value = int(self.label[1:])
            new_display_int *= button_value
        elif self.label[0] == '/':
            button_value = int(self.label[1:])
            # Integer division to throw away remainder
            new_display_int //= button_value
        elif '->' in self.label:
            parts = self.label.split('->')
            new_display_string = new_display_string.replace(parts[0], parts[1])
            new_display_int = int(new_display_string)
        elif self.label == 'oct':
            octal_string = oct(new_display_int)
            # Returns format 0o###, so remove first two chars
            new_display_string = octal_string[2:]
            new_display_int = int(new_display_string)
        elif self.label == 'bksp':
            if (len(new_display_string) > 1):
                new_display_string = new_display_string[0:-1]
                new_display_int = int(new_display_string)
        else:
            new_display_string += self.label
            new_display_int = int(new_display_string)

        new_display_string = str(new_display_int)
        # logging.debug(f'NEW: {new_display_string}')
        # Part 02 - do not update display if this operation would make it 5+ characters long
        if (len(new_display_string) > 4):
            return current_display_string
        else:
            return new_display_string

def part_1_naive(buttons: list[str]):
    possible_results: dict[int, str] = {}
    for buttons_pressed in range(1, PART_1_BUTTON_SEQUENCE_LENGTH+1):
        permutations = list(itertools.product(buttons, repeat=buttons_pressed))
        logging.debug(f'\t\tNUM PERMUTATIONS OF LENGTH {buttons_pressed}: {len(permutations)}')
        for permutation in permutations:
            result = do_button_sequence(permutation)
            possible_results.setdefault(result, " ".join(permutation))
    possible_ints = possible_results.keys()
    print(f'\t\tFound {len(possible_ints)} unique numbers')
    print(f'\t\tSummed: {sum(possible_ints)}')

def do_button_sequence(buttons: tuple[str, ...]):
    display_string = '0'
    for button in buttons:
        test = Button(button)
        display_string = test.press(display_string)
    return int(display_string)

def part_2(buttons: list[str]):
    # Start with a single 'new' node that has our starting value
    numbers_seen: set[int] = set()
    unprocessed_numbers: set[int] = set([0])

    while len(unprocessed_numbers) > 0:
        # print(f'PROCESSING: {unprocessed_numbers}')
        results_of_all_button_presses: set[int] = set()
        for number in unprocessed_numbers:
            for button_string in buttons:
                button = Button(button_string)
                new_display_string = button.press(str(number))
                results_of_all_button_presses.add(int(new_display_string))
        # Add all numbers we just processed to the set of numbers we've handled
        numbers_seen.update(unprocessed_numbers)
        # Trim the results of this iteration down by removing numbers we've already seen/processed
        unprocessed_numbers = results_of_all_button_presses - numbers_seen
        # print(f'NOW SEEN: {numbers_seen}')
    print(f'\t\tFound {len(numbers_seen)} unique numbers')
    print(f'\t\tSummed: {sum(numbers_seen)}')
    return numbers_seen

def part1_with_part2_algorithm(buttons: list[str]):
    # Start with a single 'new' node that has our starting value
    numbers_seen: set[int] = set()
    unprocessed_numbers: set[int] = set([0])

    for _ in range(0, PART_1_BUTTON_SEQUENCE_LENGTH+1):
        # print(f'PROCESSING: {unprocessed_numbers}')
        results_of_all_button_presses: set[int] = set()
        for number in unprocessed_numbers:
            for button_string in buttons:
                button = Button(button_string)
                new_display_string = button.press(str(number))
                results_of_all_button_presses.add(int(new_display_string))
        # Add all numbers we just processed to the set of numbers we've handled
        numbers_seen.update(unprocessed_numbers)
        # Trim the results of this iteration down by removing numbers we've already seen/processed
        unprocessed_numbers = results_of_all_button_presses - numbers_seen
        # print(f'NOW SEEN: {numbers_seen}')
    print(f'\t\tFound {len(numbers_seen)} unique numbers')
    print(f'\t\tSummed: {sum(numbers_seen)}')
    return numbers_seen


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

    print('\t=== PART 01 (with smarter algorithm from part 2) ===')
    part1_with_part2_algorithm(buttons)
    part1_smarter_end = time.perf_counter()
    print(f'\t\tPart 01 (Smarter) Runtime: {part1_smarter_end - part1_end:.4f} seconds')

    print('\t=== PART 02 ===')
    part_2(buttons)
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_smarter_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')