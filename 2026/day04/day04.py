from pathlib import Path
import time
import re
import itertools
import logging

logging.basicConfig(level=logging.INFO, format="%(message)s")

possible_characters = 'roygbv'

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

def get_instruction_valid_for_barcode(instruction: str, barcode: str):
    repeats = (len(barcode) // len(instruction)) + 1
    for _ in range(0, len(instruction)):
        regex_string = (instruction * repeats)[0:len(barcode)]
        barcode_regex = barcode.replace('?', '.')
        # logging.debug(instruction)
        # logging.debug(f'Regex: {regex_string}')
        # logging.debug(f'     : {barcode_regex}')
        # logging.debug(f'     : {re.fullmatch(barcode_regex, regex_string)}')
        if re.fullmatch(barcode_regex, regex_string):
            logging.debug(f'\t\tFound match of {instruction} against {barcode}')
            return instruction
        instruction = instruction[-1:] + instruction[:-1]
    return None

def get_instruction_for_barcode_naive(barcode: str):
    # logging.debug(f'\tBARCODE: {barcode}')
    # If all ?, then just return one instruction
    if all(char == '?' for char in barcode):
        return 'r'
    
    unique_chars_dict = dict.fromkeys(barcode)
    unique_chars_dict.pop('?', None)
    unique_chars = "".join(unique_chars_dict)
    unique_chars_set = set(unique_chars)

    # If just one legible character, just return that
    if len(unique_chars) == 1:
        return unique_chars[0]

    # Plan: Loop through all permutations of the unique characters, of increasing size, until a match is found or instruction length > barcode (should not happen)
    for permutation_length in range(len(unique_chars), len(barcode)+1):
        logging.debug(f'PERMUTATION LENGTH: {permutation_length}')
        # Get all permutations that contain each unique character at least once
        permutations = ["".join(permutation) 
                        for permutation in itertools.product(unique_chars, repeat=permutation_length)
                        if set(permutation) == unique_chars_set]
        logging.debug(permutations)
        for permutation in permutations:
            valid_instruction = get_instruction_valid_for_barcode(permutation, barcode)
            if valid_instruction:
                return valid_instruction

    raise ValueError(f'Could not find match for {barcode}')

"""
Thoughts: 
      When printing using the instruction, the same characters will appear in the same spots in every "cycle" of the instruction.

      So, for an instruction of a given length to be valid for a barcode, when the barcode is sliced into chunks of that length,
      the character at a given index of EVERY slice MUST be either the wildcard OR the instruction's character at that index.

      e.g. splitting "o??v???y" into an instruction of length 4 is NOT possible because:
        o??v
        ???y
      has conflicting characters in the 4th slot (v and y), but length 5 IS possible because:
        o??v?
        ??y
      has no conflicting characters in any column -- the solution in this case is some form of "o?yv?"

Plan:
      We can iterate through increasing instruction lengths (cycle lengths) and use this
      grid/column-based check to determine whether an instruction of that length is possible.

      We could also build the instruction this way, if needed.
"""
def get_instruction_for_barcode_faster(barcode: str):
    logging.debug(barcode)
    # If all ?, then just return one instruction
    if all(char == '?' for char in barcode):
        return 'r'
    
    unique_chars_dict = dict.fromkeys(barcode)
    unique_chars_dict.pop('?', None)
    unique_chars = "".join(unique_chars_dict)
    # If just one legible character, just return that
    if len(unique_chars) == 1:
        return unique_chars[0]
    
    # Iterate through cycle-lengths, starting with the number of unique characters in the original barcode (since we know they all must appear once)
    for cycle_length in range(len(unique_chars), len(barcode)+1):
        # Split the barcode into slices of the cycle length
        # OPTIMIZATION: Could use third argument (step) to directly get the list of chars in each column of the cycle grid?
        slices = [barcode[start:start+cycle_length] for start in range(0, len(barcode), cycle_length)]
        logging.debug(slices)
        # Iterate through each "column" of the grid of slices and verify whether more than one unique legible character appears -- if so, this cycle length is invalid
        instruction = get_valid_instruction_of_cycle_length_valid_for_slices(cycle_length, slices)
        if instruction:
            return instruction

    raise ValueError(f'Could not find valid instruction for barcode {barcode}')

def get_valid_instruction_of_cycle_length_valid_for_slices(cycle_length: int, slices: list[str]):
    # Iterate through each "column" of the grid of slices
    built_instruction = ''
    for column in range(0, len(slices[0])):
        # Verify whether more than one unique legible character appears in this column -- if so, this cycle length is invalid
        unique_chars_in_column = set(s[column:column+1] for s in slices) - {'', '?'}
        if len(unique_chars_in_column) > 1:
            return None
        elif len(unique_chars_in_column) == 1:
            built_instruction += unique_chars_in_column.pop()
        else:
            built_instruction += '?'
    return built_instruction


if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 04 ===')
    script_dir = Path(__file__).resolve().parent
    barcodes = read_file(f"{script_dir}/input.txt")
    # barcodes = read_file(f"{script_dir}/sample_input.txt")
    # barcodes = read_file(f"{script_dir}/sample_input_part2.txt")
    print('\t=== PART 01 ===')
    total_instructions = 0
    logging.debug(f'\t\t{"=== Barcode".rjust(15, " ")} : Instruction ===')
    
    for barcode in barcodes:
        logging.debug(f'{'====' * 20}')
        instruction = get_instruction_for_barcode_faster(barcode)
        logging.debug(f'\t\t{barcode.rjust(15, " ")} : {instruction}')
        total_instructions += len(instruction)
    print(f'\t\tTotal Instruction Length: {total_instructions}')
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    combined_barcode = "".join(barcodes)
    logging.debug(f'\t\tCombined Barcode: {combined_barcode}')
    instruction = get_instruction_for_barcode_faster(combined_barcode)
    print(f'\t\tInstruction for combined Barcode: {instruction}')
    print(f'\t\tInstruction Length: {len(instruction)}')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')