import time

class PerformanceTimer:
    start_time: float
    last_perf_time: float
    def __init__(self):
        self.start_time = time.perf_counter()
        self.last_perf_time = self.start_time

    def checkpoint(self, label: str):
        current_time = time.perf_counter()
        print(f'\t\t{label} Runtime: {current_time - self.last_perf_time:.4f} seconds')
        self.last_perf_time = current_time

    def total(self):
        current_time = time.perf_counter()
        print(f'\tTotal Runtime: {current_time - self.start_time:.4f} seconds')
        
def add_coords(first: tuple[int, int], second: tuple[int, int]) -> tuple[int, int]:
    x,y = tuple(a + b for a,b in zip(first, second))
    return (x, y)

def subtract_coords(first: tuple[int, int], second: tuple[int, int]) -> tuple[int, int]:
    x,y = tuple(a - b for a,b in zip(first, second))
    return (x, y)

def grid_distance_between_coords(first: tuple[int, int], second: tuple[int, int]) -> int:
    difference = subtract_coords(first, second)
    return abs(difference[0]) + abs(difference[1])
