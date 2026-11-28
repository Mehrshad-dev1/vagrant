""" auto-checks on 'agent' and 'layout' outputs. """

VALID_SHAPES = {"rectangle", "ellipse", "diamond"}


# ---------- auto-checks on WHAT (agent output) ----------
def check_structure(diagram, case):
    problems = []
    nodes = diagram.get("nodes", [])
    items = nodes + diagram.get("edges", [])
    
    ids = [n["id"] for n in nodes]
    if len(ids) != len(set(ids)):
        problems.append("duplicate node ids")

    for n in nodes:
        if n.get("shape") not in VALID_SHAPES:
            problems.append(f"invalid shape: {n.get('shape')}")

    labels = " ".join(str(n.get("label", "")).lower() for n in items)
    for kw in case.get("expectedKeywords", []):
        if kw.lower() not in labels:
            problems.append(f"missing keyword: {kw}")

    return problems


# ---------- auto-checks on WHERE (layout output) ----------
def _overlap(a, b):
    """ are two rectangles overlapping? """
    return not (
        a["x"] + a["width"] <= b["x"] or b["x"] + b["width"] <= a["x"] or
        a["y"] + a["height"] <= b["y"] or b["y"] + b["height"] <= a["y"]
    )


def check_no_overlap(nodes):
    problems = []
    for i in range(len(nodes)):
        for j in range(i + 1, len(nodes)):
            if _overlap(nodes[i], nodes[j]):
                problems.append(f"overlap: {nodes[i]['id']} & {nodes[j]['id']}")
    return problems


def _center(n):
    return n["x"] + n["width"] / 2, n["y"] + n["height"] / 2


def _inside(px, py, n):
    return (n["x"] < px < n["x"] + n["width"] and
            n["y"] < py < n["y"] + n["height"])


def check_arrows_through_nodes(diagram, samples=50):
    """ assume arrows are straight lines from source center to target center,
    and check if they pass through any other nodes. """
    by_id = {n["id"]: n for n in diagram["nodes"]}
    problems = []
    for e in diagram["edges"]:
        (x1, y1), (x2, y2) = _center(by_id[e["source"]]), _center(by_id[e["target"]])
        for other in diagram["nodes"]:
            if other["id"] in (e["source"], e["target"]):
                continue
            for k in range(1, samples):
                t = k / samples
                if _inside(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, other):
                    problems.append(
                        f"arrow {e['source']}->{e['target']} crosses {other['id']}")
                    break
    return problems


def check_overlapping_arrows(diagram):
    """two arrows overlap if they have the same source and target, or if they are"""
    pairs = {(e["source"], e["target"]) for e in diagram["edges"]}
    return [f"arrows {a}<->{b} on same line"
            for a, b in pairs if (b, a) in pairs and a < b]