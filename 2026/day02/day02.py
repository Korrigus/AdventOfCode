from pathlib import Path
from collections import Counter
import time

# Dict of values to use for comparing waypoints to each other
program_values = dict((item, index) for index, item in enumerate('roygbv'))

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").rstrip('\r\n')

def get_distance_between_waypoints(current: str, next: str):
    distance = program_values.get(next, 0) - program_values.get(current, 0)
    if distance <= 0:
        # If distance is <= 0, we have "looped" to the start of the waypoint cycle again, so add a full cycle of distance
        distance += len(program_values)
    return distance

def get_distance(program_string: str):
    # Add starting position
    program = 'r' + program_string
    total_distance = 0
    for index, char in enumerate(program):
        if index >= len(program) - 1:
            return total_distance
        next_char = program[index + 1]
        distance = get_distance_between_waypoints(char, next_char)
        # print(f'\t{char} → {next_char}: {distance}')
        total_distance += distance
    return total_distance

# Greedy Algorithm:
#   Farthest distance between two orders will ALWAYS be one full cycle (i.e. r -> r), so:
#       - Get a tally of how many times each waypoint appears
#       - Move to the waypoint that is farthest from the current waypoint
#       - Continue moving to that waypoint until all of that type are exhausted
#       - Repeat
def get_greedy_distance(program_string: str):
    current_waypoint = 'r'
    total_distance = 0
    # Use Counter to get an easy tally of how many times each waypoint appears
    counter = Counter(program_string)
    remaining_waypoints = counter.most_common()
    print(f'\t\tWaypoints: {remaining_waypoints}')
    # Farthest distance
    while len(remaining_waypoints) > 0:
        # Find the farthest single waypoint from our current position
        farthest_waypoint = max(remaining_waypoints, key=lambda waypoint: get_distance_between_waypoints(current_waypoint, waypoint[0]))
        distance_to_first_waypoint = get_distance_between_waypoints(current_waypoint, farthest_waypoint[0])
        print(f'\t\tFarthest waypoint: {current_waypoint} → {farthest_waypoint[0]} with distance {distance_to_first_waypoint}')
        # Move to the waypoint
        total_distance += distance_to_first_waypoint
        # Move to all other waypoints of that type for maximum distance
        total_distance += (farthest_waypoint[1] - 1) * len(program_values)
        # Update current waypoint
        current_waypoint = farthest_waypoint[0]

        remaining_waypoints.remove(farthest_waypoint)
    return total_distance


if __name__ == "__main__":
    start = time.perf_counter()
    print('=== Day 02 ===')
    script_dir = Path(__file__).resolve().parent

    # print(f'\tUsing waypoint values: {program_values}')
    # program = 'roygbvroygbvroygbv'
    program = read_file(f"{script_dir}/input.txt")

    print(f'\t=== PART 01 ===')
    distance = get_distance(program)
    print(f'\t\tTotal Distance: {distance}')
    part1_end = time.perf_counter()
    print(f'\t\tPart 01 Runtime: {part1_end - start:.4f} seconds')
    
    print(f'\t=== PART 02 ===')
    greedy_distance = get_greedy_distance(program)
    print(f'\t\tTotal Distance: {greedy_distance}')
    part2_end = time.perf_counter()
    print(f'\t\tPart 02 Runtime: {part2_end - part1_end:.4f} seconds')
    
    print(f'\tTotal Runtime: {part2_end - start:.4f} seconds')

