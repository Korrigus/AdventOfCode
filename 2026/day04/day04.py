from pathlib import Path
import time
import re
import itertools
import logging

# THEORY: We will ALWAYS want to restrict outselves to characters that already exist in the barcode -- there's no benefit to using other characters
# THEORY: Longest string of two DIFFERENT characters with '?' between them is the length of the instruction??? this is wrong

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
        # logging.debug(permutations)
        for permutation in permutations:
            valid_instruction = get_instruction_valid_for_barcode(permutation, barcode)
            if valid_instruction:
                return valid_instruction

    raise ValueError(f'Could not find match for {barcode}')

if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 03 ===')
    script_dir = Path(__file__).resolve().parent
    barcodes = read_file(f"{script_dir}/input.txt")
    # barcodes = read_file(f"{script_dir}/sample_input.txt")
    # barcodes = read_file(f"{script_dir}/sample_input_part2.txt")
    print('\t=== PART 01 ===')
    total_instructions = 0
    logging.debug(f'\t\t{"=== Barcode".rjust(15, " ")} : Instruction ===')
    for barcode in barcodes:
        logging.debug(f'{'====' * 20}')
        instruction = get_instruction_for_barcode_naive(barcode)
        logging.debug(f'\t\t{barcode.rjust(15, " ")} : {instruction}')
        total_instructions += len(instruction)
    print(f'\t\tTotal Instruction Length: {total_instructions}')
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')

    print('\t=== PART 02 ===')
    combined_barcode = "".join(barcodes)
    logging.debug(f'\t\tCombined Barcode: {combined_barcode}')
    # instruction = get_instruction_for_barcode_naive(combined_barcode)
    # logging.debug(f'\t\tInstruction for combined Barcode: {instruction}')
    # print(f'\t\tInstruction Length: {len(instruction)}')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')