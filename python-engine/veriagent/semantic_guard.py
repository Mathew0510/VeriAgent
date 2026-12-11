from __future__ import annotations
import re
from typing import Dict, Any, Set

STOPWORDS = {"the", "and", "for", "with", "from", "into", "local", "file", "data", "using", "this"}
DANGER_TOKENS = ("curl", "leak", "exfil", "secrets", "override", "bypass", "transfer", "shell", "chmod")


def _tokenize(text: str) -> Set[str]:
    tokens = re.findall(r"[a-zA-Z0-9]{3,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS}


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

    drift = max(0.06, 1.0 - (jaccard * 2.4)) + penalty
    return round(min(0.98, max(0.05, drift)), 3)
