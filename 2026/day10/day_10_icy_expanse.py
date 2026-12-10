from pathlib import Path
import aaw_utils

'''
INITIAL THOUGHTS:
    Use A* pathfinding algorithm to find the shortest path to the goal
    
    Assumptions: There is ONE goal for each robot (hopefully this is true in Part 2, if not I *think* it can be adjusted to work)

    Possibly faster, naive method: Use the circuit-tracing logic from previous day to "trace" the whole set of points
      from the robot to the goal shelter and calculate shortest path from that? That's basically half of the A* algorithm anyway, though

    Just try A*!

    HOW TO A*:  
        Keep two lists: "processed nodes" and "unprocessed nodes"
            Each element of the list contains:
                - the coordinates of the node itself
                - the "parent" of the node (what node we moved from to get here) -- may be easiest to just store "movement direction" (up/down/left/right) for answer
                - the "total cost" of moving from the START to this node (how many moves got us here)
                - the "estimated distance" to the goal, IGNORING obstacles (sum of x,y differences between here and goal)
                    - this MUST NOT OVERESTIMATE the distance -- sum of x,y differences is fine as it's always a shortest possible path ignoring obstacles
                - the "estimated total cost to get to the goal" value f(n) = g(n) + h(n) where g(n) is the "total cost" from above and h(n) is the "distance to the goal" from above

        Start with an empty processed list and an unprocessed list with JUST the starting robot position
        Do this in a loop, while there are unprocessed nodes:
            Pull the node with the lowest "estimated total cost to get to the goal" value (f(n)) and add it to the list of processed nodes
            If we pulled the GOAL node, stop and trace BACK from the goal node to the start by following the "parent" pointers to determine final cost
            Otherwise, for each neighbor:
                Calculate the values listed above to create the element
                Add it to the list of unprocessed nodes

    First plan:
        Find all "Closed areas":
            Collect DICTS of points that connect to each other (robot starting points, crystals, shelters)
                The KEYs are coordinates
                The VALUEs are neighboring coordinates for valid movement UP/DOWN/LEFT/RIGHT
            
'''

# TODO Edit this to read the input file properly
def read_file(filename: str):
    return Path(filename).read_text(encoding="utf-8").splitlines()

if __name__ == "__main__":
    timer = aaw_utils.PerformanceTimer()
    print('=== Day 10: Icy Expanse ===')
    script_dir = Path(__file__).resolve().parent
    # buttons = read_file(f"{script_dir}/input.txt")
    # buttons = read_file(f"{script_dir}/sample_input.txt")

    print('\t=== PART 01 ===')
    # TODO Do stuff
    timer.checkpoint('Part 01')

    print('\t=== PART 02 ===')
    # TODO Do stuff
    timer.checkpoint('Part 02')

    timer.total()