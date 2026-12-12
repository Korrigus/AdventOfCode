from pathlib import Path
import aaw_utils
import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")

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
#                   - All source numbers >= (1000 + 200 = 1200) would NEVER satisfy the predicate even after applying the opeartion -- no need to do the math on those numbers
#                   - All source numbers < 1200 WOULD satisfy the predicate, so we ALWAYS need to apply the reverse operation to them
#           This would still involve checking if every number satisfies the predicate or not...
#
# NEW IDEA: The above logic is basically translating "acc + 200 if acc < 1000" to "add 200 to ALL NUMBERS < 1000, do nothing to ALL NUMBERS >= 1000"
#           Can I smartly store the source numbers as RANGES, and selectively apply the math to only the ranges that would satisify the predicate?
#           e.g. with the above "acc + 200 if acc < 1000" if I had a source "set of ranges" of {(0, 900), (1000, 2000)} (representing 1900 numbers), applying this line would be simple:
#               - the first range (0, 900), when the operation is reversed, is (-200, 700) -- these both satisfy the predicate, so the whole range is modified
#               - the second range (1000, 2000), when the operation is reversed, is (800, 1800) -- only SOME of this range satisfies the predicate, so:
#                   - "split" the range AT THE PREDICATE NUMBER -> (800, 1800) becomes (800, 999) and (1000, 1800)
#                   - Re-reverse the operation for the range that DOES NOT satisfy the operation, since they shouldn't have had it applied in the first place
#                   - We now have (800, 999) and (1200, 2000), which WOULD BECOME the original (1000, 2000) range after applying the operation!
#               - After all ranges are handled/split, "combine" ranges to avoid balooning the number of elements we operate on:
#                   - If the new ranges are {(200, 599), (500, 700), (800, 999), (1000, 1100)}
#                   - Combine them into {(200, 700), (800, 1100)}
#           Repeat this process, and built a "dynamic" list of number ranges
#           This would be more performant in most cases, unless the source set FREQUENTLY skips just one number (e.g. {1, 3, 5, 7, 9}) which prevents merging of number ranges
#           Just try it and deal with that if it comes up!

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
# See thoughts at start of file for general process
# Note to self: Both low and high ends of the range are INCLUSIVE e.g. (2026, 2026) is ONLY the number 2026
#               This means that to tell if two ranges A & B should be merged, A[1] must be >= B[0] (assuming they are sorted by low-end)
def part_2(desired_location_id: int = 2026):
    # Making this a LIST so that I can sort by low-end of the range and easily merge them, we'll see if it has to be more performant that than
    # Start with one number range consisting of JUST the desired location ID -- it will "split" as needed
    source_number_ranges: list[tuple[int, int]] = [(desired_location_id, desired_location_id)]
    source_number_ranges_after_line: list[tuple[int, int]] = []
    # Parse through the lines backwards
    for idx, line in enumerate(lines[::-1]):
        # if idx == 61:
        #     break
        logging.debug(f'PARSING LINE {idx + 1} with {len(source_number_ranges)} source number ranges! Line: {line}')
        logging.debug(f'\tSOURCE: {source_number_ranges}')
        operation = line[0]
        predicate = line[1]
        # add = source_numbers_after_line.add
        # Exhaust all currently-calculated possible source numbers
        for number_range in source_number_ranges:
            logging.debug(f'\t\tPARSING: {number_range}')
            # Calculate the result of "reversing the operation" on this whole range
            operand_number_range: tuple[int, int] = (int(operation[1]), int(operation[1]))
            match operation[0]:
                case '+': # acc = acc + num -> reversed_acc = acc - num 
                    range_with_reverse_operation_applied = aaw_utils.subtract_coords(number_range, operand_number_range)
                case '-': # acc = acc - num -> reversed_acc = num - acc
                    range_with_reverse_operation_applied = aaw_utils.subtract_coords(operand_number_range, number_range)
                    # Reverse the numbers to keep them in order
                    range_with_reverse_operation_applied = (range_with_reverse_operation_applied[1], range_with_reverse_operation_applied[0])
                case _:
                    raise ValueError('Unknown operation')
            logging.debug(f'\t\tWITH REVERSE OPERATION APPLIED: {range_with_reverse_operation_applied}')

            if not predicate:
                # No predicate, so we always apply the operation -- just use the result
                source_number_ranges_after_line.append(range_with_reverse_operation_applied)
                logging.debug(f'\t\t\tJUST ADD, NO PREDICATE!')
            else:
                # First, split the SOURCE (un-reversed) range
                split_range = split_number_range_on_predicate(number_range, predicate)
                # Save the appropriate range based on predicate (LOW range for '>', HIGH range for '<')
                unreversed_range_to_add = split_range[0] if predicate[0] == '>' else split_range[1]

                # Next, split the REVERSED range
                split_reversed_range = split_number_range_on_predicate(range_with_reverse_operation_applied, predicate)
                # Save the appropriate range based on predicate (HIGH range for '>', LOW range for '<')
                reversed_range_to_add = split_reversed_range[1] if predicate[0] == '>' else split_reversed_range[0]

                # Add both number ranges to the new list of ranges, ensuring low and high end are in order
                logging.debug(f'\t\t\tAFTER APPLYING OPERATION, ADDING {unreversed_range_to_add} & {reversed_range_to_add}')
                if unreversed_range_to_add:
                    source_number_ranges_after_line.append(unreversed_range_to_add)
                if reversed_range_to_add:
                    source_number_ranges_after_line.append(reversed_range_to_add)

                # if not need_to_split_number_range(number_range, predicate):
                #     # No need to split, just add the result since the whole range is still good after applying the operation
                #     source_number_ranges_after_line.append(range_with_reverse_operation_applied)
                #     logging.debug(f'\t\t\tJUST ADD, NO SPLIT NEED!')
                #     continue
                # else:
                #     # Split the range at the predicate number, e.g. (800, 1200) split at 1000 becomes (800, 999) and (1000, 1200)
                #     if predicate[0] == '>':
                #         # e.g. if checking '>', we split UP ON the predicate number itself
                #         #      "acc + -5 if acc > 10" with (10, 10) itself becomes (10, 10) and (15, 15)
                #         #      "acc + -5 if acc > 10" with ( 9, 11)        becomes ( 9, 10) and (15, 16)
                #         #           - (9 MUST come from 9, 10 could come from either 10 OR 15, 11 MUST come from 16)
                #         #           - This is basically:
                #         #               - Splitting the range on the predicate and DUPLICATING the predicate value (9, 11) -> (9,10) & (10,11)
                #         #               - Undoing the operation on the HIGH RANGE (9,10) & (10,11) -> (9,10) & (15,16)
                #         # So, "undo" the reverse-operation on the HIGH RANGE since they would have satisfied the predicate
                #         low_range = (range_with_reverse_operation_applied[0], predicate[1])
                #         high_range = (predicate[1], range_with_reverse_operation_applied[1])
                #         range_to_undo = 'HIGH'
                #         logging.debug(f'\t\t\tSPLITTING HIGH')
                #     else: # '<'
                #         # e.g. if checking '<', we split DOWN ON the predicate number itself
                #         #      "acc + -5 if acc < 10" with (10, 10) itself becomes ( 5,  5) and (10, 10)
                #         #      "acc + -5 if acc < 10" with ( 9, 11)        becomes (10, 11) and (14, 15)
                #         #           - (9 MUST come from 14, 10 could come from either 10 OR 15, 11 MUST come from 11)
                #         #           - This is basically:
                #         #               - Splitting the range on the predicate and DUPLICATING the predicate value (9, 11) -> (9,10) & (10,11)
                #         #               - Undoing the operation on the LOW RANGE (9,10) & (10,11) -> (14,15) & (10,11)
                #         # So, "undo" the reverse-operation on the LOW RANGE since they would have satisfied the predicate
                #         low_range = (range_with_reverse_operation_applied[0], predicate[1])
                #         high_range = (predicate[1], range_with_reverse_operation_applied[1])
                #         range_to_undo = 'LOW'
                #         logging.debug(f'\t\t\tSPLITTING LOW')

                #     # Apply the operation in the forward direction again to "reverse the reversing"
                #     logging.debug(f'\t\t\tSPLIT TO {low_range}, {high_range} | APPLYING {operand_number_range}')
                #     match operation[0], range_to_undo:
                #         case '+','HIGH':
                #             high_range = aaw_utils.add_coords(high_range, operand_number_range)
                #         case '+','LOW':
                #             low_range = aaw_utils.add_coords(low_range, operand_number_range)
                #         case '-','HIGH':
                #             high_range = aaw_utils.subtract_coords(operand_number_range, high_range)
                #         case '-','LOW':
                #             low_range = aaw_utils.subtract_coords(operand_number_range, low_range)
                #         case _:
                #             raise ValueError('Unknown operation')
                #     # Add both number ranges to the new list of ranges, ensuring low and high end are in order
                #     logging.debug(f'\t\t\tAFTER APPLYING OPERATION {low_range}, {high_range} | SORTED {ensure_range_in_order(low_range)}, {ensure_range_in_order(high_range)}')
                #     source_number_ranges_after_line.append(ensure_range_in_order(low_range))
                #     source_number_ranges_after_line.append(ensure_range_in_order(high_range))
        logging.debug(f'\tAFTER OPERATIONS: {source_number_ranges_after_line}')

        # === Combine Overlapping Number Ranges! === 
        # e.g. {(0, 10), (5, 15), (15, 25), (30, 50)} -> {(0, 25), (30, 50)}
        #      {(0, 10), (5, 15), (20, 25), (30, 50)} -> {(0, 15), (20, 50)}
        #      {(0, 10), (5, 15), (20, 25), (26, 50)} -> {(0, 15), (20, 50)}
        # Sort by low_end of each range so we can iterate through it simply
        source_number_ranges_after_line.sort(key=lambda r: r[0])
        combined_number_ranges: list[tuple[int, int]] = []
        low_end = source_number_ranges_after_line[0][0]
        high_end = source_number_ranges_after_line[0][1]
        for number_range in source_number_ranges_after_line:
            # "Combine" ranges by tracking the high-end until it's still lower than the low-end of the range we're looking at "combining"
            if high_end >= number_range[0] - 1:
                high_end = number_range[1]
            else:
                # We've hit a range that doesn't overlap with all of the previous ranges, so add that combined range to our new list and start a new "combined" range
                combined_number_ranges.append((low_end, high_end))
                low_end = number_range[0]
                high_end = number_range[1]
        # Add the final range to the list
        combined_number_ranges.append((low_end, high_end))

        # Parse the next line using all of the combined resulting numbers for this line
        logging.debug(f'\tCOMBINED: {combined_number_ranges}')
        source_number_ranges = combined_number_ranges
        source_number_ranges_after_line = []
    # Print the set of numbers that could have been used to get the desired output
    logging.debug(f'\t\tPOSSIBLE SOURCE NUMBER RANGES: {source_number_ranges}')
    print(f'\t\tTOTAL POSSIBLE SOURCE NUMBER RANGES: {sum(b - a + 1 for (a,b) in source_number_ranges)}')

def part_2_no_ranges(desired_location_id: int = 2026):
    source_numbers: set[int] = {desired_location_id}
    source_numbers_after_line = set[int]()
    # Parse through the lines backwards
    for idx, line in enumerate(lines[::-1]):
        # if idx == 61:
        #     break
        logging.debug(f'PARSING LINE {idx + 1} with {len(source_numbers)} source numbers: {line}')
        # logging.debug(f'{source_numbers}')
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
    # logging.debug(f'RETURNING: {source_numbers}')
    logging.debug(f'\t\t=== MANUAL FOR CHECKING ===')
    logging.debug(f'\t\tTOTAL POSSIBLE SOURCE NUMBERS: {len(source_numbers)}')
    logging.debug(f'\t\t{sorted(source_numbers)[0]} | {sorted(source_numbers)[-1]}')
    return source_numbers

# Returns EITHER a tuple of the LOW and HIGH ranges (if the input was split)
#         OR a tuple of the whole input range and None, with the whole range being in appropriate high/low range spot (if the input was not split)
def split_number_range_on_predicate(number_range: tuple[int, int], predicate: tuple[str, int]) -> tuple[tuple[int,int] | None, tuple[int, int] | None]:
    if number_range[0] > predicate[1]:
        # Whole input range is higher than the predicate
        return (None, number_range)
    elif number_range[1] < predicate[1]:
        # Whole input range is lower than the predicate
        return (number_range, None)
    else:
        # Range contains predicate, so split it appropriately
        low_range = (number_range[0], predicate[1] - 1)
        high_range = (predicate[1] + 1, number_range[1])
        # Keep the predicate value itself in the appropriate range based on condition
        if predicate[0] == '>':
            low_range = (number_range[0], predicate[1])
        else:
            high_range = (predicate[1], number_range[1])
        return (low_range, high_range)

def need_to_split_number_range(number_range: tuple[int, int], predicate: tuple[str, int]) -> bool:
    if predicate[0] == '>':
        # e.g. if checking '>', we split the LOW end on the predicate number itself
        return number_range[0] <= predicate[1] or predicate[1] < number_range[1]
    else:
        # e.g. if checking '<', we split the LOW end on the predicate number itself
        return number_range[0] < predicate[1] or predicate[1] <= number_range[1]

def ensure_range_in_order(number_range: tuple[int, int]) -> tuple[int, int]:
    (x, y) = tuple(sorted(number_range))
    return (x, y)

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
    # part_2_no_ranges()
    timer.checkpoint('Part 02')

    timer.total()