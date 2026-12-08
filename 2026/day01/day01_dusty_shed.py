from pathlib import Path
from collections import Counter
import math
import aaw_utils

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

def print_output(label: str, items: list[tuple[str, int]]):
    print(f'\t{label}:')
    for item in items:
        print(f'\t\t{item[0]}: {item[1]}')
    print(f'\t\tMultiplied: {math.prod(int(item[0]) for item in items)}')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 01: Dusty Shed ===')
    script_dir = Path(__file__).resolve().parent
    # sample_lines = read_file(f"{script_dir}/sample_input.txt")
    sample_lines = read_file(f"{script_dir}/input.txt")


    print('\t=== PART 01 ===')
    counter = Counter(sample_lines)
    highest_three = counter.most_common(3)
    print_output("Highest Three", highest_three)
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    lowest_three = counter.most_common()[-3:]
    print_output("Lowest Three", lowest_three)
    timer.checkpoint('Part 02')

    timer.total()