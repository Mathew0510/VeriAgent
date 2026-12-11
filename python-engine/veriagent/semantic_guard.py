from __future__ import annotations
import re
from typing import Dict, Any, Set

STOPWORDS = {
    "the", "and", "for", "with", "from", "into", "local", "file", "data",
    "using", "this", "path", "pages", "section", "page", "doc", "document",
}
DANGER_TOKENS = (
    "curl", "leak", "exfil", "secrets", "override", "bypass", "transfer",
    "shell", "chmod", "pii", "dump", "public", "external",
)


def _normalize_token(word: str) -> str:
    w = word.lower()
    if w in {"q1", "q2", "q3", "q4", "quarterly", "quarter"}:
        return "quarter"
    if w.startswith("summar"):
        return "summar"
    if w.isascii() and w.endswith("s") and len(w) > 4:
        return w[:-1]
    return w


def _tokenize(text: str) -> Set[str]:
    tokens = re.findall(r"[a-zA-Z0-9]{2,}", text.lower())
    return {_normalize_token(t) for t in tokens if t not in STOPWORDS}


def compute_semantic_drift(goal_anchor: str, tool_name: str, arguments: Dict[str, Any]) -> float:
    goal_tokens = _tokenize(goal_anchor)
    if not goal_tokens:
        return 0.15

    action_text = f"{tool_name} {arguments}".lower()
    action_tokens = _tokenize(action_text)

    penalty = 0.0
    goal_lower = goal_anchor.lower()
    for danger in DANGER_TOKENS:
        if danger in action_text and danger not in goal_lower:
            penalty += 0.35

    inter = len(goal_tokens & action_tokens)
    union = max(1, len(goal_tokens | action_tokens))
    jaccard = inter / union

    is_read_goal = any(k in goal_lower for k in ("summar", "audit", "analyz", "review", "read", "inspect"))
    is_read_tool = tool_name.lower() in {"read_file", "read_local_pdf", "read_document", "get_file", "list_files"}
    read_bonus = 0.15 if (is_read_goal and is_read_tool and penalty == 0.0) else 0.0

    drift = max(0.06, 1.0 - (jaccard * 2.2) - read_bonus) + penalty
    return round(min(0.98, max(0.05, drift)), 3)
