import json
from backend.agent import generate_diagram
from backend.layout import layout
from evals.checks import (check_structure, check_no_overlap,
                          check_arrows_through_nodes, check_overlapping_arrows)


with open("evals/datasets/golden.json", encoding="utf-8") as f:
    data = json.load(f)
    print('file opened')
cases = data if isinstance(data, list) else data.get("cases", [])

passed = 0
for case in cases:
    try:
        diagram = generate_diagram([{"role": "user", "content": case["input"]}])
        laid = layout(diagram)
        problems = (check_structure(diagram, case)
                    + check_no_overlap(laid["nodes"])
                    + check_arrows_through_nodes(laid)
                    + check_overlapping_arrows(laid))
    except Exception as ex:
        problems = [f"crash: {ex}"]

    status = "PASS" if not problems else "FAIL"
    passed += not problems
    print(f"[{status}] {case['id']}")
    for p in problems:
        print(f"    - {p}")

print(f"\n{passed}/{len(cases)} passed")