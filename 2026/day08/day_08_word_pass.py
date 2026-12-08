from pathlib import Path
import aaw_utils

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
        NOTICED A PATTERN:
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
        EASIER WAY:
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

        On any given step N, the total length we've added to the full text is N + (N-1) + (N-2) + (N-3)
            This is a formula: Sum = N(N-1) / 2
            This gives us the length of the extra text added at that step

            Plan:
                Use above to find the step N that created the character at a desired index
                    total characters added = desired char - seed length
                    N(N-1) / 2 = total characters added
                    2*N(N-1) = total characters added
                    N(N-1) = 2 * total characters added
                    N^2 = approx 2 * total characters added
                    N = sqrt(2 * total characters added)
                Find where in that previous step the character was copied from
                Repeat until we get back to the original seed string

                Do all of this for each character we want to find and build the password

        Edit: I'm tired and this is no longer fun -- stopping, lmao
"""
def part_2():
    global password_length
    extended_start = password_start
    extended_start = 6
    password_length = 6
    #
    print(f'\t\tNEED CHARACTERS {extended_start} THROUGH {extended_start + password_length}')
    # starting_char = extended_start - len(seed)
    password = ''
    for i in range(1, 6):
        print(f'STARTING AT {i}')
        print(f'2^{i}: {pow(2, i)}')
        print(f'2^{i} mod {len(seed)}: {pow(2, i, len(seed))}')
        print(f'Using index: {pow(2, i, len(seed)) - 2}')
        seed_char = (pow(2, i, len(seed)) - 1) % len(seed)
        print(f'SEED CHAR AT {seed_char - 1}: {seed[seed_char-1]}')
        # test = (i * 2) % len(seed)
        # print(f'\t{i}')
        # print(f'\t{i * 2}')
        # print(f'\t{i * 2} % {len(seed)}')
        # print(f'\t{i * 2 % len(seed)}')
        # print(f'\tNEW ATTEMPT AT {test}: {seed[test]}')
        print('======')
        # password += seed[seed_char-1]
    print(f'\t\tPASSWORD: {password}')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 08: Word Pass ===')
    script_dir = Path(__file__).resolve().parent
    # read_file(f"{script_dir}/input.txt")
    read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    part_1()
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    part_2()
    timer.checkpoint('Part 02')

    timer.total()