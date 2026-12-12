from pathlib import Path
import aaw_utils

# TODO Edit this to read the input file properly
lines: list[str] = []
def read_file(filename: str):
    global lines
    lines = Path(filename).read_text(encoding="utf-8").splitlines()

def part_1(initial_value: int = 0):
    acc = initial_value
    operation: None | tuple[str, int] = None
    predicate: None | tuple[str, int] = None
    for line in lines:
        operation = None
        predicate = None
        # Don't care about "acc = "
        parts = line[6:].split(' if ')
        # If we detected an 'if' segment, parse it out
        if len(parts) > 1:
            if_parts = parts[1].split()
            predicate = (if_parts[1], int(if_parts[2]))
        # Parse out the main operation
        operation_parts = parts[0].split()
        if operation_parts[1] == '+':
            operation = ('+', int(operation_parts[2]))
        elif operation_parts[1] == '-':
            operation = ('-', int(operation_parts[0]))
        else:
            raise ValueError('Could not determine operation')

        # Skip this line if the accumulator doesn't satisfy the condition to run it
        if predicate:
            if predicate[0] == '<' and acc >= predicate[1]:
                continue
            elif predicate[0] == '>' and acc <= predicate[1]:
                continue
        # Apply the operation
        match operation[0]:
            case '+':
                acc += operation[1]
            case '-':
                acc = operation[1] - acc
    print(f'\t\tACCUMULATED VALUE: {acc}')
        

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 11: Sprawling Warehouse ===')
    script_dir = Path(__file__).resolve().parent
    # read_file(f"{script_dir}/input.txt")
    read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    part_1(2026)
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()