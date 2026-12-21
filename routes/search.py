import math
import sys

from flask import Blueprint, render_template, request, jsonify


def linear_search(arr, target):
    for i, element in enumerate(arr):
        if element == target:
            return i
    return -1


def binary_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high:
        mid = (low + high) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1


def ternary_search(arr, target, left, right):
    if left <= right:
        mid1 = left + (right - left) // 3
        mid2 = right - (right - left) // 3
        if arr[mid1] == target:
            return mid1
        elif arr[mid2] == target:
            return mid2
        elif target < arr[mid1]:
            return ternary_search(arr, target, left, mid1 - 1)
        elif target > arr[mid2]:
            return ternary_search(arr, target, mid2 + 1, right)
        else:
            return ternary_search(arr, target, mid1 + 1, mid2 - 1)
    return -1


def binary_search_range(arr, target, left, right):
    while left <= right:
        mid = left + (right - left) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1


def exponential_search(arr, target):
    if arr[0] == target:
        return 0
    i = 1
    n = len(arr)
    while i < n and arr[i] <= target:
        i *= 2
    return binary_search_range(arr, target, i // 2, min(i, n) - 1)


def interpolation_search(arr, target):
    low, high = 0, len(arr) - 1
    while low <= high and target >= arr[low] and target <= arr[high]:
        if low == high:
            if arr[low] == target:
                return low
            return -1
        pos = low + ((target - arr[low]) * (high - low)) // (arr[high] - arr[low])
        if arr[pos] == target:
            return pos
        elif arr[pos] < target:
            low = pos + 1
        else:
            high = pos - 1
    return -1


def jump_search(arr, target):
    n = len(arr)
    jump = int(math.sqrt(n))
    left, right = 0, 0
    while right < n and arr[right] < target:
        left = right
        right += jump
    for i in range(left, min(right + 1, n)):
        if arr[i] == target:
            return i
    return -1


# Webpage

search_bp = Blueprint('search', __name__)
MIN_ITEMS = 2
MAX_ITEMS = 50
MAX_VALUE = 99

# Every search above is called the same way: search(list, target)
ALGORITHMS = {
    'linear': linear_search,
    'binary': binary_search,
    'ternary': lambda a, t: ternary_search(a, t, 0, len(a) - 1),
    'exponential': exponential_search,
    'interpolation': interpolation_search,
    'jump': jump_search,
}

# What the page shows for each algorithm
INFO = {
    'linear': {
        'title': 'Linear Search',
        'desc': 'Checks every element one by one, from the start, until it finds the target or runs out of elements.',
        'funcs': [linear_search],
    },
    'binary': {
        'title': 'Binary Search',
        'desc': 'Needs a sorted array. Looks at the middle element and throws away the half that cannot hold the target.',
        'funcs': [binary_search],
    },
    'ternary': {
        'title': 'Ternary Search',
        'desc': 'Like binary search, but uses two middle points to split the search space into three parts.',
        'funcs': [ternary_search],
    },
    'exponential': {
        'title': 'Exponential Search',
        'desc': 'Doubles the index (1, 2, 4, 8...) until it passes the target, then runs binary search inside that range.',
        'funcs': [binary_search_range, exponential_search],
    },
    'interpolation': {
        'title': 'Interpolation Search',
        'desc': 'Guesses where the target should be from its value, the way you would open a dictionary near the back for "zebra".',
        'funcs': [interpolation_search],
    },
    'jump': {
        'title': 'Jump Search',
        'desc': 'Jumps ahead in blocks of about the square root of n, then searches one block linearly.',
        'funcs': [jump_search],
    },
}
ORDER = list(INFO)


def page_info():
    """The title and description the page shows for each algorithm."""
    return {key: {'title': a['title'], 'desc': a['desc']} for key, a in INFO.items()}


# The searches above are plain code. To animate them, they run on a Steps list:
# it writes down every element they look at, and a trace watches their
# low/high (or left/right) variables to know which part of the array is still in play.
CODE_OBJECTS = {f.__code__ for a in INFO.values() for f in a['funcs']}
RANGE_NAMES = (('low', 'high'), ('left', 'right'))


class Steps(list):

    def __init__(self, values, target, is_jump=False):
        super().__init__(values)
        self.target = target
        self.is_jump = is_jump
        self.events = []
        self.checks = 0
        self.seen = set()                   # elements already looked at inside the current range
        self.range = (0, len(values) - 1)

    def __getitem__(self, i):
        value = super().__getitem__(i)
        if isinstance(i, int) and i not in self.seen:     # looking at the same element again counts once
            self.seen.add(i)
            self.checks += 1
            if value == self.target:
                note = f'matches the target {self.target}.'
            elif value < self.target:
                note = f'is smaller than the target {self.target}.'
            else:
                note = f'is bigger than the target {self.target}.'
            self.events += [
                {'op': 'color', 'i': i, 'c': 'active'},
                {'op': 'status', 'html': f'<strong>Checking:</strong> array[{i}] is {value}, which {note}'},
                {'op': 'sleep', 'ms': 350},
                {'op': 'color', 'i': i, 'c': 'default'},
            ]
        return value

    def __iter__(self):
        for i in range(len(self)):
            yield self[i]

    def note_range(self, local_vars):
        for lo_name, hi_name in RANGE_NAMES:
            lo, hi = local_vars.get(lo_name), local_vars.get(hi_name)
            if isinstance(lo, int) and isinstance(hi, int):
                last = len(self) - 1
                if self.is_jump:
                    hi = last                    # jump search: everything before `left` is ruled out
                lo, hi = max(lo, 0), min(hi, last)
                if (lo, hi) != self.range:
                    self.range = (lo, hi)
                    self.seen = set()
                    self.events += [{'op': 'range', 'lo': lo, 'hi': hi}, {'op': 'sleep', 'ms': 250}]
                return



def run_traced(search, steps, target):
    def line_trace(frame, event, arg):
        if event == 'line':
            steps.note_range(frame.f_locals)
        return line_trace

    def call_trace(frame, event, arg):
        return line_trace if frame.f_code in CODE_OBJECTS else None

    old = sys.gettrace()
    sys.settrace(call_trace)
    try:
        return search(steps, target)
    finally:
        sys.settrace(old)


def record_steps(algo, values, target):
    steps = Steps(values, target, is_jump=(algo == 'jump'))
    index = run_traced(ALGORITHMS[algo], steps, target)
    if index >= 0:
        steps.events += [
            {'op': 'color', 'i': index, 'c': 'found'},
            {'op': 'status', 'html': f'<strong>Found!</strong> {target} is at index {index}, after {steps.checks} checks.'},
        ]
    else:
        steps.events += [
            {'op': 'range', 'lo': 0, 'hi': -1},
            {'op': 'status', 'html': f'<strong>Not found.</strong> {target} is not in the array (searched with {steps.checks} checks).'},
        ]
    return steps.events, index


def check_input(values, target):
    """Returns an error message, or None when the array and target are fine."""
    if not isinstance(values, list) or not MIN_ITEMS <= len(values) <= MAX_ITEMS:
        return f'Use between {MIN_ITEMS} and {MAX_ITEMS} numbers.'
    for v in values:
        if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= MAX_VALUE:
            return f'Every value must be a whole number from 1 to {MAX_VALUE}.'
    if any(values[i] >= values[i + 1] for i in range(len(values) - 1)):
        return 'The array must be sorted from smallest to largest, with no repeated values.'
    if not isinstance(target, int) or isinstance(target, bool) or not 1 <= target <= MAX_VALUE:
        return f'The target must be a whole number from 1 to {MAX_VALUE}.'
    return None


@search_bp.route('/works/search')
def search_page():
    return render_template('searching.html', info=page_info(), order=ORDER,
                           max_items=MAX_ITEMS, max_value=MAX_VALUE)


@search_bp.route('/works/search/steps', methods=['POST'])
def search_steps():
    data = request.get_json(silent=True) or {}
    algo = data.get('algorithm')
    values = data.get('array')
    target = data.get('target')
    if algo not in ALGORITHMS:
        return jsonify(error='Unknown algorithm.'), 400
    error = check_input(values, target)
    if error:
        return jsonify(error=error), 400
    events, index = record_steps(algo, values, target)
    return jsonify(events=events, index=index)