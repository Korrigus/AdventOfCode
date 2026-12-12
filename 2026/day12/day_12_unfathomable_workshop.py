from pathlib import Path
import aaw_utils

# TODO Edit this to read the input file properly
lines: list[str] = []
def read_file(filename: str):
    global lines
    lines = Path(filename).read_text(encoding="utf-8").splitlines()

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 12: Unfathomable Workshop ===')
    script_dir = Path(__file__).resolve().parent
    # read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    # TODO Do stuff
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()