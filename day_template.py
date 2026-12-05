from pathlib import Path
import time

# TODO Edit this to read the input file properly
def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day ##: <title> ===')
    script_dir = Path(__file__).resolve().parent
    # buttons = read_file(f"{script_dir}/input.txt")
    # buttons = read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    # TODO Do stuff
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')