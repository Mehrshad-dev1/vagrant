"""Deterministic layout: LLM decides WHAT, this decides WHERE."""
import math
from collections import defaultdict, deque
""" 
CHAR_W = 9 	عرض تقریبی هر حرف (پیکسل)
PAD_X = 40 	حاشیهٔ افقی داخل نود
BASE_H = 70 	ارتفاع پایهٔ هر نود
MIN_W = 120 	کمترین عرض نود
GAP_X = 80 	فاصلهٔ افقی بین نودها
GAP_Y = 110 	فاصلهٔ عمودی بین ردیف‌ها
"""
CHAR_W, PAD_X, BASE_H, MIN_W = 9, 40, 70, 120
GAP_X, GAP_Y = 80, 110


def _size(node):
    w = max(MIN_W, len(str(node.get("label", ""))) * CHAR_W + PAD_X)
    h = BASE_H
    shape = node.get("shape", "rectangle")
    if shape == "ellipse":
        w, h = w * 1.2, h * 1.2     
    elif shape == "diamond":
        w, h = w * 1.5, h * 1.5
    return round(w), round(h)


def _cycle_order(ids, edges):
    """if the graph is a simple cycle, return the order of nodes in the cycle, else None."""
    if len(ids) < 3 or len(edges) != len(ids):
        return None
    nxt = {}
    for e in edges:
        if e["source"] in nxt:
            return None
        nxt[e["source"]] = e["target"]
    order, cur = [], ids[0]
    while cur not in order:
        order.append(cur)
        cur = nxt.get(cur)
        if cur is None:
            return None
    return order if len(order) == len(ids) and cur == ids[0] else None


def _circular(nodes, order):
    """ arrange nodes in a circle, in the given order."""
    by_id = {n["id"]: n for n in nodes}
    n = len(order)
    max_d = max(math.hypot(by_id[i]["width"], by_id[i]["height"]) for i in order)
    r = (max_d + GAP_X) / (2 * math.sin(math.pi / n))
    for k, nid in enumerate(order):
        a = -math.pi / 2 + 2 * math.pi * k / n        
        node = by_id[nid]
        node["x"] = round(r * math.cos(a) - node["width"] / 2)
        node["y"] = round(r * math.sin(a) - node["height"] / 2)



DUMMY_W = 30

def _back_edges(ids, edges):
    """DFS: index of edges that create cycles (to be reversed)."""
    adj = defaultdict(list)
    for i, e in enumerate(edges):
        adj[e["source"]].append((i, e["target"]))
    state, back = {}, set()

    def dfs(u):
        state[u] = 1
        for i, v in adj[u]:
            if state.get(v) == 1:
                back.add(i)
            elif v not in state:
                dfs(v)
        state[u] = 2

    for u in ids:
        if u not in state:
            dfs(u)
    return back


def _levels(ids, dag):
    """longest-path layering: every edge goes at least one level down."""
    indeg = {i: 0 for i in ids}
    out = defaultdict(list)
    for s, t in dag:
        out[s].append(t)
        indeg[t] += 1
    level = {i: 0 for i in ids}
    q = deque(i for i in ids if indeg[i] == 0)
    while q:
        u = q.popleft()
        for v in out[u]:
            level[v] = max(level[v], level[u] + 1)
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    return level


def _sort_by_bary(order, lv, ref_layer, nbrs):
    pos = {v: i for i, v in enumerate(ref_layer)}
    cur = {v: i for i, v in enumerate(order[lv])}

    def key(v):
        ps = [pos[u] for u in nbrs[v] if u in pos]
        return sum(ps) / len(ps) if ps else cur[v]

    order[lv].sort(key=key)


def _inside(n, x, y):
    """آیا نقطهٔ (x, y) داخل شکل نود n است؟"""
    a, b = n["width"] / 2, n["height"] / 2
    dx = abs(x - (n["x"] + a)) / a
    dy = abs(y - (n["y"] + b)) / b
    shape = n.get("shape", "rectangle")
    if shape == "diamond":
        return dx + dy <= 1
    if shape == "ellipse":
        return dx * dx + dy * dy <= 1
    return dx <= 1 and dy <= 1


def _clip(n, inner, outer):
    """نقطه‌ای که خط inner→outer از لبهٔ نود n خارج می‌شود (جست‌وجوی دودویی)."""
    (x0, y0), (x1, y1) = inner, outer
    if _inside(n, x1, y1):          # نود مقصد داخل همین نود است؛ کاری نمی‌شود کرد
        return [round(x1), round(y1)]
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if _inside(n, x0 + (x1 - x0) * mid, y0 + (y1 - y0) * mid):
            lo = mid
        else:
            hi = mid
    return [round(x0 + (x1 - x0) * hi), round(y0 + (y1 - y0) * hi)]


def _layered(nodes, edges):
    by_id = {n["id"]: n for n in nodes}
    ids = list(by_id)
    valid = [e for e in edges
             if e["source"] in by_id and e["target"] in by_id
             and e["source"] != e["target"]]

    # 1) break cycles
    back = _back_edges(ids, valid)
    dag = [(e["target"], e["source"]) if k in back else (e["source"], e["target"])
           for k, e in enumerate(valid)]

    # 2) layering
    level = _levels(ids, dag)
    layers = defaultdict(list)
    for i in ids:
        layers[level[i]].append(i)

    # 3) dummy nodes for long edges
    width = {i: by_id[i]["width"] for i in ids}
    down, chains = defaultdict(list), {}
    for k, (s, t) in enumerate(dag):
        prev, chain = s, []
        for lv in range(level[s] + 1, level[t]):
            d = f"__d{k}_{lv}"
            layers[lv].append(d)
            width[d] = DUMMY_W
            down[prev].append(d)
            chain.append(d)
            prev = d
        down[prev].append(t)
        chains[k] = chain
    up = defaultdict(list)
    for u, vs in down.items():
        for v in vs:
            up[v].append(u)

    # 4) crossing reduction (barycenter, a few sweeps)
    max_lv = max(layers)
    order = [layers[lv] for lv in range(max_lv + 1)]
    for _ in range(4):
        for lv in range(1, max_lv + 1):
            _sort_by_bary(order, lv, order[lv - 1], up)
        for lv in range(max_lv - 1, -1, -1):
            _sort_by_bary(order, lv, order[lv + 1], down)

    # 5) coordinates (centers aligned per row)
    max_h = max(n["height"] for n in nodes)
    row_h = max_h + GAP_Y
    cx, cy = {}, {}
    for lv, row in enumerate(order):
        total = sum(width[v] for v in row) + GAP_X * (len(row) - 1)
        x = -total / 2
        for v in row:
            cx[v], cy[v] = x + width[v] / 2, lv * row_h + max_h / 2
            x += width[v] + GAP_X
    for n in nodes:
        n["x"] = round(cx[n["id"]] - n["width"] / 2)
        n["y"] = round(cy[n["id"]] - n["height"] / 2)

    # 6) full polyline for EVERY edge: border → (dummies) → border
    PAR = 16
    groups = defaultdict(list)
    for k, e in enumerate(valid):
        groups[frozenset((e["source"], e["target"]))].append(k)
    shift = {}
    for ks in groups.values():
        for j, k in enumerate(ks):
            shift[k] = (j - (len(ks) - 1) / 2) * PAR

    for k, e in enumerate(valid):
        s, t = e["source"], e["target"]
        mid = [[cx[d], cy[d]] for d in chains[k]]
        if k in back:
            mid = mid[::-1]
        off = shift[k]
        a = [cx[s] + off, cy[s]]
        b = [cx[t] + off, cy[t]]
        seq = [a] + mid + [b]
        start = _clip(by_id[s], a, seq[1])
        end = _clip(by_id[t], b, seq[-2])
        e["points"] = [start] + [[round(x), round(y)] for x, y in mid] + [end]



            
''' 
def _layered(nodes, edges):
    """up to down create graph. use bfs to assign levels, then arrange each level in a row."""
    ids = [n["id"] for n in nodes]
    has_in = {e["target"] for e in edges}
    level = {}
    roots = [i for i in ids if i not in has_in] or ids[:1]
    for start in roots + ids:                
        if start in level:
            continue
        level[start] = 0
        queue = [start]
        while queue:
            u = queue.pop(0)
            for e in edges:
                if e["source"] == u and e["target"] not in level:
                    level[e["target"]] = level[u] + 1
                    queue.append(e["target"])

    rows = {}
    for n in nodes:
        rows.setdefault(level[n["id"]], []).append(n)
    row_h = max(n["height"] for n in nodes) + GAP_Y
    for lv, row in rows.items():
        total = sum(n["width"] for n in row) + GAP_X * (len(row) - 1)
        x = -total / 2
        for n in row:
            n["x"], n["y"] = round(x), lv * row_h
            x += n["width"] + GAP_X
'''

def layout(diagram: dict) -> dict:
    """make copy of diagram and add x,y,width,height to each node, and return it."""
    nodes = [dict(n) for n in diagram.get("nodes", [])]
    edges = [dict(e) for e in diagram.get("edges", [])]
    for n in nodes:
        n["width"], n["height"] = _size(n)
    if not nodes:
        return {"nodes": [], "edges": edges}

    order = _cycle_order([n["id"] for n in nodes], edges)
    if order:
        _circular(nodes, order)     
    else:
        _layered(nodes, edges)
    return {"nodes": nodes, "edges": edges}