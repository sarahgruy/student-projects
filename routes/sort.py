from flask import Blueprint, render_template, request, jsonify


def bubble_sort(a):
    n = len(a)
    for i in range(n - 1):
        for j in range(n - i - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]


def selection_sort(a):
    n = len(a)
    for i in range(n):
        m = i
        for j in range(i + 1, n):
            if a[j] < a[m]:
                m = j
        a[i], a[m] = a[m], a[i]


def insertion_sort(a):
    for i in range(1, len(a)):
        key = a[i]
        j = i - 1
        while j >= 0 and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key


def merge_sort(a, lo, hi):
    if lo >= hi: return
    mid = (lo + hi) // 2
    merge_sort(a, lo, mid); merge_sort(a, mid + 1, hi)
    merged = []
    i, j = lo, mid + 1
    while i <= mid and j <= hi:
        if a[i] <= a[j]:
            merged.append(a[i]); i += 1
        else:
            merged.append(a[j]); j += 1
    while i <= mid:
        merged.append(a[i]); i += 1
    while j <= hi:
        merged.append(a[j]); j += 1
    a[lo:hi + 1] = merged


def quicksort(a, lo, hi):
    if lo >= hi: return
    pivot = a[hi]
    i = lo
    for j in range(lo, hi):
        if a[j] < pivot:
            a[i], a[j] = a[j], a[i]
            i += 1
    a[i], a[hi] = a[hi], a[i]
    quicksort(a, lo, i - 1); quicksort(a, i + 1, hi)


# Webpage

sorting_bp = Blueprint('sorting', __name__)
MIN_ITEMS = 2
MAX_ITEMS = 10
MAX_VALUE = 50

# Every sort above is called the same way: sort(list)
ALGORITHMS = {
    'bubble': bubble_sort,
    'selection': selection_sort,
    'insertion': insertion_sort,
    'merge': lambda a: merge_sort(a, 0, len(a) - 1),
    'quick': lambda a: quicksort(a, 0, len(a) - 1),
}
NAMES = {'bubble': 'Bubble sort', 'selection': 'Selection sort', 'insertion': 'Insertion sort',
         'merge': 'Merge sort', 'quick': 'Quicksort'}


class Steps(list):
    """A list that notes down every read and write, so the page can animate the sort.
    The sort functions above never know about it, they just see a normal list."""

    def __init__(self, values):
        super().__init__(values)
        self.events = []

    def __getitem__(self, i):
        value = super().__getitem__(i)
        if isinstance(i, int):
            self.events += [
                {'op': 'color', 'i': i, 'c': 'active'},
                {'op': 'status', 'html': f'<strong>Reading:</strong> array[{i}] is {value}.'},
                {'op': 'sleep', 'ms': 400},
                {'op': 'color', 'i': i, 'c': 'default'},
            ]
        return value

    def __setitem__(self, i, value):
        if isinstance(i, slice):
            places = list(range(*i.indices(len(self))))
            value = list(value)
            super().__setitem__(i, value)
            for place, v in zip(places, value):
                self.write(place, v)
        else:
            super().__setitem__(i, value)
            self.write(i, value)

    def write(self, i, value):
        self.events += [
            {'op': 'set', 'i': i, 'v': value},
            {'op': 'color', 'i': i, 'c': 'mark'},
            {'op': 'status', 'html': f'<strong>Writing:</strong> {value} goes into array[{i}].'},
            {'op': 'sleep', 'ms': 300},
            {'op': 'color', 'i': i, 'c': 'default'},
        ]


def record_steps(algo, values):
    steps = Steps(values)
    ALGORITHMS[algo](steps)
    steps.events.append({'op': 'status', 'html': f'<strong>Complete!</strong> {NAMES[algo]} finished.'})
    return steps.events, list(steps)


def check_array(values):
    """Returns an error message, or None when the array is fine."""
    if not isinstance(values, list) or not MIN_ITEMS <= len(values) <= MAX_ITEMS:
        return f'Use between {MIN_ITEMS} and {MAX_ITEMS} numbers.'
    for v in values:
        if not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= MAX_VALUE:
            return f'Every value must be a whole number from 1 to {MAX_VALUE}.'
    return None


@sorting_bp.route('/works/sorting')
def sorting_page():
    return render_template('sorting.html')


@sorting_bp.route('/works/sorting/steps', methods=['POST'])
def sorting_steps():
    data = request.get_json(silent=True) or {}
    algo = data.get('algorithm')
    values = data.get('array')
    if algo not in ALGORITHMS:
        return jsonify(error='Unknown algorithm.'), 400
    error = check_array(values)
    if error:
        return jsonify(error=error), 400
    events, result = record_steps(algo, values)
    return jsonify(events=events, sorted=result)