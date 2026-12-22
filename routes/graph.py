import re
from math import ceil, hypot, pi, sin, cos

from flask import Blueprint, render_template, request, redirect, url_for, flash, session


# ---- Graph with classes (module 9, Vertex and Graph) ----

class Vertex:
    def __init__(self, key):
        self.id = key
        self.connectedTo = {}

    def addNeighbor(self, nbr, weight=0):
        self.connectedTo[nbr] = weight

    def __str__(self):
        return str(self.id) + ' connectedTo: ' + str([x.id for x in self.connectedTo])

    def getConnections(self):
        return self.connectedTo.keys()

    def getId(self):
        return self.id

    def getWeight(self, nbr):
        return self.connectedTo[nbr]


class Graph:
    def __init__(self):
        self.vertList = {}
        self.numVertices = 0

    def addVertex(self, key):
        self.numVertices = self.numVertices + 1
        newVertex = Vertex(key)
        self.vertList[key] = newVertex
        return newVertex

    def getVertex(self, n):
        if n in self.vertList:
            return self.vertList[n]
        else:
            return None

    def __contains__(self, n):
        return n in self.vertList

    def addEdge(self, f, t, weight=0):
        if f not in self.vertList:
            nv = self.addVertex(f)
        if t not in self.vertList:
            nv = self.addVertex(t)
        self.vertList[f].addNeighbor(self.vertList[t], weight)

    def getVertices(self):
        return self.vertList.keys()

    def __iter__(self):
        return iter(self.vertList.values())

    def removeEdge(self, f, t):
        del self.vertList[f].connectedTo[self.vertList[t]]

    def removeVertex(self, key):
        gone = self.vertList.pop(key)
        self.numVertices = self.numVertices - 1
        for v in self.vertList.values():          # drop every edge that pointed at it
            v.connectedTo.pop(gone, None)


# ---- Graph as a dictionary (module 9, dictionary version) ----

def to_dictionary(graph):
    return {v.getId(): [w.getId() for w in v.getConnections()] for v in graph}


def generate_edges(graph):
    edges = []
    for node in graph:
        for neighbour in graph[node]:
            edges.append((node, neighbour))
    return edges


# ---- Walking the graph ----

def bfs(graph, start):
    """Visit the closest vertices first. Returns the vertices in the order they were visited."""
    visited = [start]
    queue = [start]
    while queue:
        current = queue.pop(0)
        for nbr in graph.getVertex(current).getConnections():
            if nbr.getId() not in visited:
                visited.append(nbr.getId())
                queue.append(nbr.getId())
    return visited


def dfs(graph, start, visited=None):
    """Go as deep as possible before backing up. Returns the vertices in the order they were visited."""
    if visited is None:
        visited = []
    visited.append(start)
    for nbr in graph.getVertex(start).getConnections():
        if nbr.getId() not in visited:
            dfs(graph, nbr.getId(), visited)
    return visited


# Webpage

graph_bp = Blueprint('graph', __name__)
MAX_VERTICES = 10
MAX_LEN = 5
TRAVERSALS = {'bfs': 'Breadth-first', 'dfs': 'Depth-first'}

# Drawing sizes (pixels) for the SVG picture of the graph
PAD, SIDE = 36, 7


def load_graph():
    g = Graph()
    data = session.get('graph') or {}
    for key in data.get('v', []):
        g.addVertex(key)
    for f, t, w in data.get('e', []):
        g.addEdge(f, t, w)
    return g


def save_graph(g):
    session['graph'] = {
        'v': list(g.getVertices()),
        'e': [[v.getId(), w.getId(), v.getWeight(w)] for v in g for w in v.getConnections()],
    }


def back(kind, message, **params):
    """Every result is flashed, then the page reloads (highlights travel in the address)."""
    if message:
        flash(message, kind)
    return redirect(url_for('graph.graph_page', **params))


def has_edge(g, f, t):
    return f in g and t in g and g.getVertex(t) in g.getVertex(f).getConnections()


def arrow(f, t, weight):
    return f'{f} \u2192 {t}' + (f' (weight {weight})' if weight else '')


def build_drawing(g, hk, k, k2, both, trav):
    """Work out where every vertex, arrow and weight goes so the template only has to print them."""
    ids = list(g.getVertices())
    n = len(ids)
    r = max(22, 4.5 * max([len(i) for i in ids] + [1]) + 6)          # longer names get bigger circles
    big_r = 0 if n < 2 else max(80, (r + 24) / sin(pi / n))           # circle the vertices sit on
    size = 2 * (big_r + r + PAD)
    width, height = max(size, 360), size
    cx, cy = width / 2, height / 2

    pos = {}
    for i, key in enumerate(ids):
        angle = -pi / 2 + 2 * pi * i / n
        pos[key] = (cx + big_r * cos(angle), cy + big_r * sin(angle))

    nbrs = set()
    if hk == 'nbr' and k in g:
        nbrs = {w.getId() for w in g.getVertex(k).getConnections()}
    trav_set = set(trav[1:])

    def node_state(key):
        if hk == 'new' and key == k:
            return 'new'
        if (hk == 'nbr' and key == k) or (trav and key == trav[0]):
            return 'found'
        return 'nbr' if key in nbrs or key in trav_set else ''

    def edge_state(f, t):
        if hk == 'edge' and ((f, t) == (k, k2) or (both and (f, t) == (k2, k))):
            return 'new'
        if (hk == 'weight' and (f, t) == (k, k2)) or (hk == 'nbr' and f == k):
            return 'found'
        return ''

    edges = []
    for v in g:
        for w in v.getConnections():
            f, t = v.getId(), w.getId()
            (x1, y1), (x2, y2) = pos[f], pos[t]
            dx, dy = x2 - x1, y2 - y1
            dist = hypot(dx, dy)
            ux, uy = dx / dist, dy / dist
            # if there is an arrow back the other way too, slide this one sideways so the two sit side by side
            off = SIDE if v in w.getConnections() else 0
            nx, ny = -uy * off, ux * off
            cut = (r * r - off * off) ** 0.5              # where the line meets the circle
            sx, sy = x1 + nx + ux * cut, y1 + ny + uy * cut
            ex, ey = x2 + nx - ux * (cut + 2), y2 + ny - uy * (cut + 2)
            d = f'M {sx:.1f} {sy:.1f} L {ex:.1f} {ey:.1f}'
            lx, ly = (sx + ex) / 2, (sy + ey) / 2
            weight = v.getWeight(w)
            edges.append({
                'd': d,
                'state': edge_state(f, t),
                'label': {'x': round(lx, 1), 'y': round(ly, 1), 'text': weight} if weight else None,
            })

    nodes = [{'data': key, 'x': round(pos[key][0], 1), 'y': round(pos[key][1], 1), 'state': node_state(key)}
             for key in ids]
    return {'nodes': nodes, 'edges': edges, 'r': round(r, 1), 'width': round(width), 'height': round(height)}


def clean(name):
    return request.form.get(name, '').strip()


def handle_basics():
    action = request.form.get('action', '')
    vertex, src, dst = clean('value'), clean('src'), clean('dst')
    weight_raw = clean('weight')
    two_way = request.form.get('two_way') == '1'
    g = load_graph()

    if action == 'enter':          # Enter pressed in a text box: add an edge if one was typed, else a vertex
        action = 'add_edge' if (src or dst) else 'add_vertex'

    if action == 'add_vertex':
        if vertex == '':
            return back('error', 'Enter a vertex first.')
        if len(vertex) > MAX_LEN:
            return back('error', f'Please keep the vertex name to {MAX_LEN} characters or fewer.')
        if vertex in g:
            return back('error', f'"{vertex}" is already in the graph. Each vertex can only appear once.')
        if g.numVertices >= MAX_VERTICES:
            return back('error', f'The demo graph holds up to {MAX_VERTICES} vertices. Remove one first.')
        g.addVertex(vertex)
        save_graph(g)
        return back('success', f'Added vertex "{vertex}".', hk='new', k=vertex)

    if action in ('add_edge', 'remove_edge', 'weight'):
        if src == '' or dst == '':
            return back('error', 'Enter both the From and the To vertex first.')
        if len(src) > MAX_LEN or len(dst) > MAX_LEN:
            return back('error', f'Please keep vertex names to {MAX_LEN} characters or fewer.')

        if action == 'add_edge':
            if src == dst:
                return back('error', 'An edge needs two different vertices.')
            if weight_raw == '':
                weight = 0
            elif re.fullmatch(r'[0-9]{1,3}', weight_raw):
                weight = int(weight_raw)
            else:
                return back('error', 'The weight must be a whole number from 0 to 999 (leave it empty for 0).')
            new_vertices = len({src, dst} - set(g.getVertices()))
            if g.numVertices + new_vertices > MAX_VERTICES:
                return back('error', f'The demo graph holds up to {MAX_VERTICES} vertices. Remove one first.')
            existed = has_edge(g, src, dst)
            g.addEdge(src, dst, weight)          # a missing vertex is created for you
            if two_way:
                g.addEdge(dst, src, weight)
            save_graph(g)
            word = 'Updated' if existed else 'Added'
            shape = f'{src} \u2194 {dst}' if two_way else f'{src} \u2192 {dst}'
            msg = f'{word} edge {shape}' + (f' (weight {weight})' if weight else '') + '.'
            return back('success', msg, hk='edge', k=src, k2=dst, b='1' if two_way else None)

        for name in (src, dst):
            if name not in g:
                return back('error', f'"{name}" is not in the graph.')
        if not has_edge(g, src, dst):
            return back('error', f'There is no edge from "{src}" to "{dst}".')

        if action == 'remove_edge':
            g.removeEdge(src, dst)
            msg = f'Removed edge {src} \u2192 {dst}.'
            if two_way and has_edge(g, dst, src):
                g.removeEdge(dst, src)
                msg = f'Removed the edges between "{src}" and "{dst}" in both directions.'
            save_graph(g)
            return back('success', msg)

        weight = g.getVertex(src).getWeight(g.getVertex(dst))
        return back('success', f'The weight from "{src}" to "{dst}" is {weight}.', hk='weight', k=src, k2=dst)

    if action in ('remove_vertex', 'neighbors'):
        if vertex == '':
            return back('error', 'Enter a vertex first.')
        if len(vertex) > MAX_LEN:
            return back('error', f'Please keep the vertex name to {MAX_LEN} characters or fewer.')
        if vertex not in g:
            return back('error', f'"{vertex}" is not in the graph.')
        if action == 'remove_vertex':
            g.removeVertex(vertex)
            save_graph(g)
            return back('success', f'Removed vertex "{vertex}" and every edge attached to it.')
        conns = list(g.getVertex(vertex).getConnections())
        if not conns:
            return back('success', f'"{vertex}" has no outgoing edges.', hk='nbr', k=vertex)
        listed = ', '.join(w.getId() + (f' (weight {g.getVertex(vertex).getWeight(w)})' if g.getVertex(vertex).getWeight(w) else '')
                           for w in conns)
        return back('success', f'"{vertex}" connects to: {listed}.', hk='nbr', k=vertex)

    if action in TRAVERSALS:
        if g.numVertices == 0:
            return back('error', 'The graph is empty, so there is nothing to walk through.')
        start = vertex or next(iter(g.getVertices()))
        if start not in g:
            return back('error', f'"{start}" is not in the graph.')
        return back('success', None, trav=action, k=start)

    if action == 'sample_weighted':
        # the weighted, directed graph from the classes example
        g = Graph()
        for i in range(6):
            g.addVertex(str(i))
        for f, t, w in [(0, 1, 5), (0, 5, 2), (1, 2, 4), (2, 3, 9), (3, 4, 7),
                        (3, 5, 3), (4, 0, 1), (5, 4, 8), (5, 2, 1)]:
            g.addEdge(str(f), str(t), w)
        save_graph(g)
        return back('success', None)

    if action == 'sample_dict':
        # the dictionary example (f has no edges at all)
        example = {'a': ['c'], 'b': ['c', 'e'], 'c': ['a', 'b', 'd', 'e'], 'd': ['c'], 'e': ['c', 'b'], 'f': []}
        g = Graph()
        for node in example:
            g.addVertex(node)
        for node, neighbours in example.items():
            for nbr in neighbours:
                g.addEdge(node, nbr)
        save_graph(g)
        return back('success', None)

    if action == 'clear':
        save_graph(Graph())          # save an EMPTY graph
        return back('success', None)

    return back('error', 'Unknown action.')


@graph_bp.route('/works/graph', methods=['GET', 'POST'])
def graph_page():
    if request.method == 'POST':
        return handle_basics()

    hk = request.args.get('hk')
    if hk not in ('new', 'edge', 'weight', 'nbr'):
        hk = None
    key, key2 = request.args.get('k'), request.args.get('k2')
    both = request.args.get('b') == '1'

    g = load_graph()
    trav = request.args.get('trav')
    order = None
    if trav in TRAVERSALS and key in g:
        order = bfs(g, key) if trav == 'bfs' else dfs(g, key)
    else:
        trav = None

    dictionary = to_dictionary(g)
    weighted = [arrow(v.getId(), w.getId(), v.getWeight(w)) for v in g for w in v.getConnections() if v.getWeight(w)]
    ctx = {
        'size': g.numVertices,
        'edge_count': sum(len(v.getConnections()) for v in g),
        'drawing': build_drawing(g, hk, key, key2, both, order or []),
        'trav_name': TRAVERSALS.get(trav),
        'trav_start': key if trav else None,
        'traversal': order,
        'dictionary': repr(dictionary),
        'edges': repr(generate_edges(dictionary)),
        'weighted': weighted,
    }
    return render_template('graph.html', **ctx)