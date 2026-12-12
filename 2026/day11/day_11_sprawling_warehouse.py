from pathlib import Path
import aaw_utils

# === PART 2 THOUGHTS ===
# (Part 1 was straightforward line parsing, so no thoughts on that)
#
# First thought is that I can work backwards from the end of the input file and "build" the set of possible numbers
#   e.g. the last line of the sample input is "acc = acc + -359"
#           this means that, if I want to end up with 2026, acc MUST equal 2026 - (-359) = 2385 when arriving at that step
#        The next line has a PREDICATE: "4769 - acc if acc < 2385"
#           this means that we could now have arrived at our sole "2385" from TWO numbers:
#               ~ 2385 itself (because it would skip the operation)
#               ~ (4769 - acc = 2385) -> 4769 - 2385 = acc (2384) (because it would apply the operation)
#           so we "split" the number that satisfies the condition (2385) into those two possible "source" numbers (2385 & 2384)
#        The next line ALSO has a PREDICATE: "acc + -1 if acc < 2384"
#           so again, for EVERY current number we've stored we need to reverse-engineer the possible "source" numbers based on the operation, and whether that operation should be applied
#               - for 2384, we get two possible "sources" for 2384 -- 2384 itself (skip the line) and 2385 (apply the operation in reverse to 2384)
#                   - Because the "reverse the operation" number (2385) does NOT satisfy the condition, we do NOT add it to the new set
#                   - Because the "skip the line" number (2384) does NOT satisfy the condition, we DO add it to the new set
#               - 2385 also has two possible sources: 2385 (skip) or 2386 (apply in reverse)
#                   - Because the "reverse the operation" number (2386) does NOT satisfy the condition, we do NOT add it to the new set
#                   - Because the "skip the line" number (2385) does NOT satisfy the rquest, we DO add it to the new set
#           so after this round, we have a the same "possible source set" of {2384, 2385}
#        In general, for each line we iterate over every "source number" we've built based on the previous lines, and:
#           - Calculate the result of "reversing the operation" for that number
#           - If the line has NO predicate, just add that number to the new set
#           - If that line DOES have a predicate:
#               - If the "reverse the operation" number DOES satisfy the predicate, add it to the new set, otherwise do NOT add it
#               - If the source number itself (skip the operation) DOES satisfy the predicate, DO NOT add it to the new set, otherwise add it
#        Each time we start parsing a new line, the "built" set becomes the source set, and we empty the built set
#        Continue this logic until all lines are parsed
#        Return the final set when parsing is done
#
# This DOES work, but is slow on the full input because we're dealing with tens of millions of possible source values by line 90+
# New idea: Can I split the source numbers out into 'Buckets' based on the operation and predicate, and selectively apply the math to only the buckets that would need it?
#           e.g. If the line is something like "acc + 200 if acc < 1000", then:
#                   - All current source numbers >= (1000 + 200 = 1200) would NEVER satisfy the predicate even after applying the opeartion -- no need to do the math on those numbers
#                   - All source numbers < 1200 WOULD satisfy the predicate, so we ALWAYS need to apply the reverse operation to them
#           This would still involve checking if every number satisfies the predicate or not...
#
# NEW IDEA: Can I smartly store the source numbers as RANGES, and selectively apply the math to only the ranges that would satisify the predicate?
#           e.g. with the above "acc + 200 if acc < 1000" if I had a source set of {(0, 900), (1000, 2000)} (representing 1900 numbers), applying this line would be simple:
#               - the first range (0, 900), when the operation is reversed, is (-200, 700) -- these both satisfy the predicate, so the whole range is modified
#               - the second range (1000, 2000), when the operation is reversed, is (800, 1800) -- only SOME of this range satisfies the predicate, so:
#                   - "split" the range AT THE PREDICATE NUMBER -> (800, 1800) becomes (800, 999) and (1000, 1800)
#                   - Re-reverse the operation for the range that DOES NOT satisfy the operation, since they shouldn't have had it applied in the first place
#                   - We now have (800, 999) and (1200, 2000), which WOULD BECOME the original (1000, 2000) range after applying the operation!
#               - After all ranges are handled/split, "combine" ranges to avoid balooning the number of elements we operate on:
#                   - If the new ranges are {(200, 599), (500, 700), (800, 999), (1000, 1100)}
#                   - Combine them into {(200, 700), (800, 1100)}
#           Could keep a set/list of "buckets" of numbers that are all contiguous (200 to 400 goes from 200 set elements to one (200, 400) element)

type operation = tuple[str, int]
type predicate = tuple[str, int]
lines: list[tuple[operation, predicate | None]] = []
def read_file(filename: str):
    global lines
    file_lines = Path(filename).read_text(encoding="utf-8").splitlines()
    for line in file_lines:
            operation: None | tuple[str, int] = None
            predicate: None | tuple[str, int] = None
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

            lines.append((operation, predicate))

def part_1(initial_value: int = 2026):
    acc = initial_value
    for line in lines:
        operation = line[0]
        predicate = line[1]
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
            case _:
                raise ValueError('Unknown operation')
    print(f'\t\tACCUMULATED VALUE: {acc}')

#~2.75s before sub-setting
#~2.40s after "for x in set" and add-caching
def part_2(desired_location_id: int = 2026):
    source_numbers: set[int] = {desired_location_id}
    source_numbers_after_line = set[int]()
    # Parse through the lines backwards
    for idx, line in enumerate(lines[::-1]):
        if idx == 61:
            break
        print(f'PARSING LINE {idx + 1} with {len(source_numbers)} source numbers: {line}')
        print(f'{source_numbers}')
        operation = line[0]
        predicate = line[1]
        add = source_numbers_after_line.add
        # Exhaust all currently-calculated possible source numbers
        for source_number in source_numbers:

            # Calculate the result of "reversing this operation" for this line
            match operation[0]:
                case '+':
                    reversed_operation_number = source_number - int(operation[1])
                case '-':
                    reversed_operation_number = int(operation[1]) - source_number
                case _:
                    raise ValueError('Unknown operation')

            if not predicate:
                # Always apply the operation, so just use the result
                add(reversed_operation_number)
            else:
                if predicate[0] == '<':
                    # If reversing the operation satisfies the predicate, it's a valid source number (because we'd apply the operation)
                    if reversed_operation_number < predicate[1]:
                        add(reversed_operation_number)
                    # If skipping the operation does NOT satisfy the predicate, keep this source number (because we would NOT apply the operation)
                    if source_number >= predicate[1]:
                        add(source_number)
                elif predicate[0] == '>':
                    # If reversing the operation satisfies the predicate, it's a valid source number (because we'd apply the operation)
                    if reversed_operation_number > predicate[1]:
                        add(reversed_operation_number)
                    # If skipping the operation does NOT satisfy the predicate, keep this source number (because we would NOT apply the operation)
                    if source_number <= predicate[1]:
                        add(source_number)

        # Parse the next line using all of the resulting numbers for this line
        source_numbers = source_numbers_after_line
        source_numbers_after_line = set[int]()
    # Return the set of numbers that could have been used to get the desired output
    # print(f'RETURNING: {source_numbers}')
    print(f'\t\tTOTAL POSSIBLE SOURCE NUMBERS: {len(source_numbers)}')
    return source_numbers



if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 11: Sprawling Warehouse ===')
    script_dir = Path(__file__).resolve().parent
    read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")
    # read_file(f"{script_dir}/test_input.txt")

    print('\t=== PART 01 ===')
    part_1()
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    part_2()
    timer.checkpoint('Part 02')

    timer.total()