"""Agent: request text -> diagram JSON (nodes + edges, without coordinates)."""
import json

from backend.llm import excalid_chat   

SYSTEM_PROMPT_V1 = """You convert user requests into a diagram as JSON.
Return ONLY JSON, no explanation, in this exact format:
{"nodes": [{"id": "a", "label": "A", "shape": "rectangle"}],
 "edges": [{"source": "a", "target": "b", "label": ""}]}
Rules:
- shape is one of: rectangle, ellipse, diamond
- every edge source/target must be an existing node id
- do NOT include coordinates
"""

PROMPTS = {"v1": SYSTEM_PROMPT_V1}   


def _extract_json(text: str) -> dict:
    """ Extracts JSON from the model output, even if it's inside ```json ... ```."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError(f"No JSON in model output: {text[:200]}")
    return json.loads(text[start:end + 1])


def _validate(d: dict) -> dict:
    """ delete the edges that refer to non-existing nodes."""
    nodes = d.get("nodes", [])
    ids = {n["id"] for n in nodes}
    edges = [e for e in d.get("edges", [])
             if e.get("source") in ids and e.get("target") in ids]
    return {"nodes": nodes, "edges": edges}


def generate_diagram(messages, current=None, version="v1"):
    if not messages:
        raise ValueError("At least one message is required")

    if version not in PROMPTS:
        raise ValueError(f"Unknown prompt version: {version}")

    # make copy so we don't modify the input messages
    prepared_messages = [dict(m) for m in messages]

    if current is not None:
        if prepared_messages[-1]["role"] != "user":
            raise ValueError("The last message must be a user request")

        prepared_messages[-1] = {
            "role": "user",
            "content": (
                "Current diagram:\n"
                f"{json.dumps(current, ensure_ascii=False)}\n\n"
                f"Request: {prepared_messages[-1]['content']}"
            ),
        }

    llm_messages = [
        {"role": "system", "content": PROMPTS[version]},
        *prepared_messages,
    ]

    text = excalid_chat(llm_messages)
    return _validate(_extract_json(text))