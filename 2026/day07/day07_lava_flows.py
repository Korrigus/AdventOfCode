from pathlib import Path
import re
import aaw_utils
import numpy as np
from typing import cast

"""
INITIAL THOUGHTS:
    Start by parsing all input lines into 3 categories:
        - Exact Coordinates
        - Coordinates based on ONE other coordinate (offset)
        - Coordinates based on TWO other coordinates (between)
    Build a Dict of Label->(x,y) items and populate with exact coordinates
    Iterate through the other two categories and RECURSIVELY calculate coordinates, since they should all boil back to some determinable coordinate

PART 2 THOUGHTS:
    Seems like we can't depend on the 'dependent' label always 'resolving' to an exact coord
    Seems like ANY of the labels in each line might be the "determinable" one, and the others all have to be based on that?
    For 'two' labels: EITHER one could be the 'resolvable' label, with the other being determined by offset
    For 'three' label: ANY TWO could be the 'resolvable' labels, with the third being determine by the other two (either between or 'extended')

    Update: Can't directly determine the coords of X because of circular dependencies..
    IT'S A SYSTEM OF EQUATIONS? GAH
        'Between' lines are basically "First + Third = 2*Second" ("A is between B and C" === "B + C = 2A")
        NO way I'm coming up with this myself -- need to turn this all into a big system of linear equations and I hate that stuff
        Solution with hints/help below
"""

lines: list[str]
known_coordinates: dict[str, tuple[int, int]] = {}
# Value is EITHER a Tuple of (<offset>, <label>) OR a Set of the TWO labels this one is dependent on
type unknown_coordinate = tuple[tuple[int,int],str] | set[str]
unknown_coordinates: dict[str, unknown_coordinate] = {}

coordinate_pairs: set[tuple[str, tuple[int, int], str]] = set()
coordinate_triplets: set[tuple[str, str, str]] = set()
labels_in_processing: set[str] = set()

def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

def part_01_parse_all_coordinates():
    global known_coordinates, unknown_coordinates, coordinate_pairs, coordinate_triplets
    # Parse input lines using regex to pull values out
    exact_regex = re.compile(r'(\w+) is at (-?\d+),(\d+)')
    one_dependency_regex = re.compile(r'(\w+) is ([+-]?\d+),([-+]?\d+) from (\w+)')
    two_dependencies_regex = re.compile(r'(\w+) is between (\w+) and (\w+)')
    for line in lines:
        if m := exact_regex.match(line):
            # Exact coordinate
            known_coordinates.setdefault(m.group(1), (int(m.group(2)), int(m.group(3))))
        elif m := one_dependency_regex.match(line):
            # Dependent on one (offset)
            coords = (int(m.group(2)), int(m.group(3)))
            unknown_coordinates.setdefault(m.group(1), (coords, m.group(4)))
            coordinate_pairs.add((m.group(1), coords, m.group(4)))
        elif m := two_dependencies_regex.match(line):
            # Dependent on two (between)
            unknown_coordinates.setdefault(m.group(1), {m.group(2), m.group(3)})
            coordinate_triplets.add((m.group(2), m.group(1), m.group(3)))
    
def add_coords(first: tuple[int, int], second: tuple[int, int]):
    x, y = tuple(a + b for a,b in zip(first, second))
    return (x, y)
def between_coords(first: tuple[int, int], second: tuple[int, int]):
    x, y = ((a + b) // 2 for a,b in zip(first, second))
    return (x, y)
def subtract_coords(first: tuple[int, int], second: tuple[int, int]):
    x, y = ((a - b for a,b in zip(first, second)))
    return (x, y)

# Pops the unknown coordinate with the input label out of the list of unknown coordinates,
# then determines the exact coordinates based on the dependent coordinate labels.
# If those coordinates are not known, recursively calculates them
def determine_unknown_coordinate(label: str):
    global known_coordinates, unknown_coordinates
    value = unknown_coordinates.pop(label)
    if isinstance(value, tuple):
        # One dependency
        offset = value[0]
        required_label = value[1]
        if required_label not in known_coordinates:
            determine_unknown_coordinate(required_label)
        required_coords = known_coordinates[required_label]
        calculated_coords = add_coords(offset, required_coords)
        known_coordinates.setdefault(label, calculated_coords)
    else:
        # Two dependencies
        required_a = value.pop()
        if required_a not in known_coordinates:
            determine_unknown_coordinate(required_a)
        required_b = value.pop()
        if required_b not in known_coordinates:
            determine_unknown_coordinate(required_b)
        coords_a = known_coordinates[required_a]
        coords_b = known_coordinates[required_b]
        calculated_coords = between_coords(coords_a, coords_b)
        known_coordinates.setdefault(label, calculated_coords)


# Pops the unknown coordinate with the input label out of the list of unknown coordinates,
# then determines the exact coordinates based on the dependent coordinate labels.
# If those coordinates are not known, recursively calculates them
def determine_unknown_coordinate_part_2(label: str, banned_label_1: str | None = None, banned_label_2: str | None = None):
    global known_coordinates, coordinate_pairs, coordinate_triplets, labels_in_processing
    print(f'DETERMINING {label}, BANNED: {labels_in_processing}')
    if label in known_coordinates:
        return

    # if pair := next((pair for pair in coordinate_pairs if (label in pair and banned_label_1 not in pair)), None):
    if pair := next((pair for pair in coordinate_pairs if (label in pair and not any(item in labels_in_processing for item in pair))), None):
        # One dependency, the other label MUST be the resolvable label
        first = pair[0]
        offset = pair[1]
        second = pair[2]
        # Other label must be resolvable
        other_label = second if label == first else first
        print(f'IN PAIR {pair}, OTHER LABEL: {other_label}')
        # Second must be resolvable
        if other_label not in known_coordinates:
            labels_in_processing.add(label)
            determine_unknown_coordinate_part_2(other_label, label)
        if other_label in known_coordinates:
            other_label_coords = known_coordinates[other_label]
            known_coordinates.setdefault(label, add_coords(offset, other_label_coords))
        print(f'Could not determine {label} based on {pair}, continuing to triplet?')

    if triplet := next((triplet for triplet in coordinate_triplets if (label in triplet and not any(item in labels_in_processing for item in triplet))), None):
        # The other TWO dependencies MUST be resolvable to determine this one
        first = triplet[0]
        second = triplet[1]
        third = triplet[2]
        other_labels = [first, second, third]
        other_labels.remove(label)
        print(f'IN TRIPLET {triplet}, THIS LABEL: {label}, OTHER LABELS: {other_labels}')
        # Determine the coords of the other two labels
        for other in other_labels:
            if other not in known_coordinates:
                labels_in_processing.add(label)
                determine_unknown_coordinate_part_2(other, other_labels[0], other_labels[1])
            if other not in known_coordinates:
                print(f'Could not determine coords for {other}, stopping execution...')
                return
        # Determine the coords of this label using the other two
        if label == first:
            offset = subtract_coords(known_coordinates[third], known_coordinates[second])
            known_coordinates.setdefault(label, subtract_coords(offset, known_coordinates[second]))
        elif label == second:
            known_coordinates.setdefault(label, between_coords(known_coordinates[first], known_coordinates[third]))
        else:
            offset = subtract_coords(known_coordinates[second], known_coordinates[first])
            known_coordinates.setdefault(label, add_coords(offset, known_coordinates[second]))
    if label in labels_in_processing:
        labels_in_processing.remove(label)

"""
    Plan for part 2 after some hints: 
        Need to solve a system of linear equations. Each equation *technically* has all other locations in it, just with coefficients of 0 for most of them
        Create a coefficient matrix (2D matrix) with <num of input rules/lines> rows and <num of unique locations> columns
            Each row represents an equation, based on the input line for that row -- set only the coefficients for the relevant locations (i.e. the ones mentioned in the line) to non-zero values
        Create dx and dy arrays with the same number of rows with the "relative to other location" data (exact points are just relative to the origin)

        Map each row to an equation of <sum of locations coefficents> = <(x, y) coordinates> to populate the above matrices
        Solve using numpy because math sucks
        Example:
            Exact   : (A is at x,y)          : A = x,y
            Delta   : (A is x,y from B)      : A = B + x,y --> A - B = x,y
            Between : (A is between B and C) : 2A = B + C  --> 2A - B - C = 0

            A is at 2,4
            A is 4,3 from B
            C is between B and D
            __A__B__C__D__   __x__   __y__
            | 1  0  0  0 |   | 2 |   | 4 |
            | 1 -1  0  0 |   | 4 |   | 3 |
            | 0 -1  2 -1 |   | 0 |   | 0 |
            --------------   -----   -----
"""
# A is at x,y -> A, x, y
type exact = tuple[str, int, int]
# A is x,y from B -> A, B, x, y
type delta = tuple[str, str, int, int]
# A is between B and C
type between = tuple[str, str, str]
def part_2():
    unique_locations: set[str] = set()
    input_rules: list[tuple[str, exact | delta | between]] = []
    for line in lines:
        match line.split():
            case a,_,_,a_coords:
                # A is at <x,y>
                unique_locations.add(a)
                input_rules.append(("exact", (a, *eval(a_coords))))
            case a,_,ab_delta,_,b:
                # A is <x,y> from B
                unique_locations.update([a, b])
                input_rules.append(("delta", (a, b, *eval(ab_delta))))
            case a,_,_,b,_,c:
                # A is between B and C
                unique_locations.update([a, b, c])
                input_rules.append(("between", (a, b, c)))
            case _:
                raise ValueError(f'Unexpected input line format: {line}')
    # Make sure each unique locations gets its own column in the coefficient array
    location_column = {location: column for column, location in enumerate(unique_locations)}

    # Build a coefficient matrix (rows = rules, columns = unique locations) for locations and delta vectors for x and y (rows = rules)
    # Intialize all entries to 0 at first -- we will populate them by parsing through all of the input rules we collected
    location_coefficients = np.zeros((len(input_rules), len(location_column)), dtype=float)
    dx = np.zeros(len(input_rules), dtype=float)
    dy = np.zeros(len(input_rules), dtype=float)

    for row, rule in enumerate(input_rules):
        match rule[0]:
            case "exact":
                # A = x,y
                a, x, y = cast(exact, rule[1])
                location_coefficients[row, location_column[a]] = 1
                dx[row] = x
                dy[row] = y
            case "delta":
                # A - B = x,y
                a, b, x, y = cast(delta, rule[1])
                location_coefficients[row, location_column[a]] = 1
                location_coefficients[row, location_column[b]] = -1
                dx[row] = x
                dy[row] = y
            case "between":
                # 2A - B - C = 0,0
                a, b, c = cast(between, rule[1])
                location_coefficients[row, location_column[a]] = 2
                location_coefficients[row, location_column[b]] = -1
                location_coefficients[row, location_column[c]] = -1
                # x and y already 0 because of .zeros() initialization
            case _:
                raise ValueError(f'Unexpected rule encountered: {rule}')

    # Use input matrices to solve using numpy
    x_coords, _, _, _ = np.linalg.lstsq(location_coefficients, dx)
    y_coords, _, _, _ = np.linalg.lstsq(location_coefficients, dy)
    print(f'\t\tSHOVEL AT {round(x_coords[location_column['SHOVEL']])}, {round(y_coords[location_column['SHOVEL']])}')
    print(f'\t\tX AT {round(x_coords[location_column['X']])}, {round(y_coords[location_column['X']])}')

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 07: Lava Flows ===')
    script_dir = Path(__file__).resolve().parent
    lines = read_file(f"{script_dir}/input.txt")
    # lines = read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    part_01_parse_all_coordinates()
    # print(f'KNOWN:\n{known_coordinates}')
    # print(f'UNKNOWN:\n{unknown_coordinates}')
    determine_unknown_coordinate('SHOVEL')
    print(f'\t\tSHOVEL COORDINATES: {known_coordinates['SHOVEL']}')
    timer.checkpoint('Part 01')

    # print(f'KNOWN:\n{known_coordinates}')
    # print(f'PAIRS:\n{coordinate_pairs}')
    # print(f'TRIPLETS:\n{coordinate_triplets}')

    print('\t=== PART 02 ===')
    # part_01_parse_all_coordinates()
    # determine_unknown_coordinate_part_2('X')
    # print(f'\t\tBIG X COORDINATES: {known_coordinates['X']}')
    # timer.checkpoint('Part 02')
    part_2()

    timer.total()