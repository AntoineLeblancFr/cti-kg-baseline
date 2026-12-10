"""One prompt skeleton for every vocabulary and both strategies.

What changes between benchmarks: the vocabulary block, the guidelines that name its types, and the
worked example (a training / demo passage of that benchmark, never a test document).
What changes between strategies: few-shot shows the example's JSON; CoT shows the same example
preceded by its <thinking> block and asks for <thinking> then <json>. Nothing else.
"""
import json
import re

from .tasks import example_json


def build_prompt(task, text, chunk_index, strategy, doc=None):
    prefix = f"C{chunk_index}_"
    guide = task.guidelines(prefix, doc)
    n = len(guide)
    guide_txt = "\n".join(f"{i}. {g}" for i, g in enumerate(guide, 1))
    ex = task.example
    ex_json = example_json(task, prefix)

    if strategy == "cot":
        last = (f"{n + 1}. First reason step by step in a <thinking> block ({task.cot_steps}), then output "
                f"the graph in a <json> block. Output format: {task.output_format}")
        example = (f"Input Text: \"{ex['text']}\"\n\n<thinking>\n{ex['thinking'].replace('{P}', prefix)}\n"
                   f"</thinking>\n<json>\n{ex_json}\n</json>")
    elif strategy == "fewshot":
        last = (f"{n + 1}. Output format: {task.output_format} Output ONLY that JSON object: no introduction, "
                f"no markdown outside the JSON.")
        example = f"Input Text: \"{ex['text']}\"\nOutput:\n{ex_json}"
    else:
        raise ValueError(f"unknown strategy {strategy}")

    return f"""You are an expert Cyber Threat Intelligence (CTI) analyst.
Your task is to extract a knowledge graph from the text, strictly following the vocabulary below.

### 1. VOCABULARY: {task.vocabulary}
{task.schema_block()}

### 2. GUIDELINES
{guide_txt}
{last}

### 3. EXAMPLE
{example}

### TEXT TO ANALYZE
{text}
"""


def parse_response(raw):
    """JSON in <json>...</json> (CoT) or the whole answer (few-shot), markdown fences removed.
    Returns (dict or None, error string or None)."""
    if not raw:
        return None, "empty answer"
    if raw.startswith("__REFUSAL__"):
        return None, "refusal: " + raw.split(":", 1)[-1]
    m = re.search(r"<json>(.*?)</json>", raw, re.DOTALL)
    body = m.group(1) if m else raw
    body = body.replace("```json", "").replace("```", "").strip()
    try:
        return json.loads(body), None
    except Exception:
        # last resort: outermost {...}
        i, j = body.find("{"), body.rfind("}")
        if 0 <= i < j:
            try:
                return json.loads(body[i:j + 1]), None
            except Exception as e:
                return None, f"json error: {e}"
        return None, "no json object"
