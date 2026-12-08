from pathlib import Path
import aaw_utils
import math

# TODO Edit this to read the input file properly
seed: str
password_start: int
password_length: int
def read_file(filename: str):
    global seed, password_start, password_length
    lines = Path(filename).read_text(encoding="utf-8").splitlines()
    seed = lines[0].split()[1]
    password_start = int(lines[1].split()[2])
    password_length = int(lines[2].split()[2])
    print(f'\tSEED: {seed}')
    print(f'\tSTART: {password_start}')
    print(f'\tLENGTH: {password_length}')

def part_1():
    extended_string = seed
    n = 1
    while len(extended_string) < password_start + password_length:
        start = n-1
        to_reverse = extended_string[start:start+n]
        # Use a step of -1 to reverse the slice
        extended_string += to_reverse[::-1]
        # print(extended_string)
        n += 1
    print(f'\t\tEXTENDED: {extended_string}')
    print(f'\t\tPASSWORD: {extended_string[password_start-1:password_start-1+password_length]}')

"""
    THOUGHTS:
        Obviously need to find a more efficient way of doing it
        ======
        Thought 1:
        Pattern?:
            The 'n'th letter of the full text we add to the seed string is the (2^n - 1)th character of the original string, looped around
            e.g.
                abcde a      (1st  (2^1 - 1) original character = 1st extended character) - idx 0  (2^1 - 2)
                ^     ^      
                abcde ac     (3rd  (2^2 - 1) original character = 2nd extended character) - idx 2  (2^2 - 2)
                  ^    ^
                abcde acb    (7th  (2^3 - 1) original character = 3rd extended character) - idx 6  (2^3 - 2)
                 ^      ^
                abcde acbe   (15th (2^4 - 1) original character = 4th extended character) - idx 15 (2^4 - 1)
                    ^    ^
                abcde acbed  (31st original character = 5th extended) - idx 30 (2^5 -2) WRONG - idx 34???
                   ^      ^
                abcde acbedc
                abcde acbedcc
                abcde acbedcca
        Use this to calculate the range of characters we need and just do math to determine which characters to pull?
            NOPE
        ======
        Thought 2:
        Easier way?
            1st starting at 1 (idx 0)
            2nd starting at 2 (idx 2)  (1 * 2)
            3rd starting at 3 (idx 6)  (2 * 3)
            4th starting at 4 (idx 14) (3 * 4)
            5th starting at 5 (idx 34) (4 * 5)
            etc.

            The 'n'th letter of the full text we add to the seed string is the (2^n - 1)th character of the original string, looped around
            e.g.
                edcba
                abcde a      (1st  (2^1 - 1) original character = 1st extended character) - idx 0  (2^1 - 2)
                ^     ^      
                abcde ac     (3rd  (2^2 - 1) original character = 2nd extended character) - idx 2  (2^2 - 2)
                  ^    ^
                abcde acb    (7th  (2^3 - 1) original character = 3rd extended character) - idx 6  (2^3 - 2)
                 ^      ^
                abcde acbe   (15th (2^4 - 1) original character = 4th extended character) - idx 14 (2^4 - 2) WRONG - idx 15 (+1)
                    ^    ^
                abcde acbed  (31st original character = 5th extended) - idx 30 (2^5 -2) WRONG - idx 34???
                   ^      ^
                abcde acbedc
                abcde acbedcc
                abcde acbedcca
            NOPE

        ======
        Thought 3, after a hint:
        On any given step N, the total length we've added to the full text is N + (N-1) + (N-2) + (N-3)
            This is a formula: Sum = N(N+1) / 2
            This gives us the length of the extra text added in step N
                e.g. In step 4, 4 * 5 / 2 == 20 / 2 == 10, so we had 10 TOTAL extra characters after step 4

            Plan:
                Use above to find the step N that created the character at a desired index
                    total characters added = desired char - seed length
                    N(N+1) / 2 = total characters added
                      2*N(N+1) = total characters added
                        N(N+1) = 2 * total characters added
                           N^2 = approx 2 * total characters added
                             N = sqrt(2 * total characters added)
                Find where in that previous step the character was copied from
                Repeat until we get back to the original seed string

                Do all of this for each character we want to find and build the password

        Edit: A fresh mind in the morning and a hint helped a lot -- FULL PLAN:
            Start with a specific character position we want to determine: c
            Determine what STEP that character was added in:
                Total Extra Characters after step (E) = (STEP * STEP + 1) / 2, which is always slightly more than (STEP^2)/2
                So, 2E >= STEP^2 or sqrt(2E) >= STEP
                Use this to determine initial potential STEP s that character was added in, and check by reversing the formula
                    we take the FLOOR of sqrt(2E), so it's possible for it to land BELOW the actual step -- check and add 1 until we hit it
                    if (s * (s+1)) / 2 >= total extra characters needed to add position i, use s, otherwise increment s and check again until we hit it
                This gives us the STEP that added character i
            Determine WHAT POSITION we pulled character i from:
                i is [total extra characters at STEP]-[desired position] characters BEFORE the last character
                This means it's that many characters INTO the substring STARTING at STEP and running for STEP characters
                We can determine that position: (Step + <desired character in step>)
            If our new desired position is in the original source string, return it
            Else, repeat above with the new desired character position

            Do this for every desired character position
            
        Concrete Example:
            abcdeacbedccaed
                ^^^^^      vvvvv
            abcdeacbedccaedebcae

            Looking for position 17 (b)
                abcdeacbedccaedebcae
                                ^
            Determine STEP:
                Required Extra Characters (E) = 17 (desired position) - 5 (seed length) = 12
                12 = (STEP * STEP+1) / 2
                sqrt(24) = initial guess for STEP = 4
                Check with STEP+1:  (4*5) / 2 == 10 extra characters -- not enough to cover position 17 (12 required > 10), so increase by 1 and try again
                                    (5*6) / 2 == 15 extra characters --     enough to cover position 17 (12 required < 15), so STEP is 5
                                    
            Determine the POSITION of the source character we pulled from to get position 17 (12th extra character):
                Total Extra Chars at Step 5 == 30 / 2 == 15, so character 12 is 15-12 = 3 characters BEFORE the last character (4th to last character, index -4)
                This means it's the 4th character INTO the substring STARTING at STEP and running for STEP characters
                    abcde a cb edc caed ebcae
                                         ^
                                    character 2 of step 5, index -4
                    abcdeacbe
                        5  ^9
                We can determine that position easily: (Step + <desired CHARACTER (not index) in step == 4> - 1) == 5 + 4 - 1 == 8

            If our new desired position is in the original source string, return it  (8 > 5, so continue)
            Else, repeat above with the new desired character position (result of running this with input 8 is 2, so return the 2nd character: 'b')

"""
def part_2(extension: int = 0):   
    # global password_length
    extended_start = password_start + extension
    # extended_start = 17
    # password_length = 3

    password = ''
    print(f'\t\tNEED CHARACTERS {extended_start} THROUGH {extended_start + password_length - 1}')
    for desired_position in range(extended_start, extended_start + password_length):
        # print(f'LOOKING FOR CHARACTER AT INDEX {desired_position - 1}')
        password += find_character_at_position_recursively(desired_position)
    print(f'\t\tFOUND PASSWORD: {password}')

def find_character_at_position_recursively(desired_position: int) -> str:
    # print(f'=== FINDING CHARACTER AT POSITION {desired_position} ===')
    # === Determine the Step that gave us the character at our desired position ===
    required_extra = desired_position - len(seed)
    step = math.floor(math.sqrt(2 * required_extra))
    while num_extra_characters_after_step(step) < required_extra:
        step += 1
    # print(f'REQUIRED EXTRA: {required_extra} | STEP GUESS: {step} -> {num_extra_characters_after_step(step)}')

    # === Determine the position of the SOURCE character that gave us the character at our desired position ===
    total_extra_characters_at_step = num_extra_characters_after_step(step)
    # print(f'TOTAL EXTRA CHARS AT STEP {step}: {total_extra_characters_at_step}')
    # Get the distance from the end of the ADDED EXTRA characters
    offset_from_end = total_extra_characters_at_step - required_extra + 1
    # print(f'OFFSET FROM END: {offset_from_end} | DESIRED CHAR IN STRING: {desired_char_in_step_string}')
    new_desired_position = step + offset_from_end - 1
    # print(f'NEW DESIRED POSITION: {step} + {offset_from_end} - 1 = {new_desired_position}')
    # print(f'TEST: {step} + {offset_from_end} = {step + offset_from_end}')

    if new_desired_position <= len(seed):
        # If the source character we're looking for is in the original seed, return it
        return seed[new_desired_position - 1]
    else:
        # Otherwise, use this same algorithm to iterate back until we reach a character in the original seed
        return find_character_at_position_recursively(new_desired_position)

def num_extra_characters_after_step(step: int) -> int:
    return (step * (step+1)) // 2

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 08: Word Pass ===')
    script_dir = Path(__file__).resolve().parent
    read_file(f"{script_dir}/input.txt")
    # read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    part_1()
    timer.checkpoint('Part 01')

    print('\t=== PART 01 USING ALGORITHM FROM PART 02 ===')
    part_2()
    timer.checkpoint('Part 01 - Smarter')

    print('\t=== PART 02 ===')
    part_2(100_000_000_000_000)
    timer.checkpoint('Part 02')

    timer.total()