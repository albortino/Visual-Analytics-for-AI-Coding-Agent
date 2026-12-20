import json
from typing import Any, Dict, List


def normalize_patronus_turn(s_idx: int, turn: Dict[str, Any]) -> Dict[str, Any]:
    """Map a single Patronus conversation turn to an ATIF-v1.8 step (Gemini Hydrogen)."""
    role = turn.get("role", "assistant")
    content = turn.get("content", "")
    if not isinstance(content, str):
        content = json.dumps(content, default=str)

    step: Dict[str, Any] = {
        "step_id": s_idx,
        "source": "user" if role == "user" else "agent",
        "message": content,
    }

    raw_tool_calls = turn.get("tool_calls") or []
    raw_tool_results = turn.get("tool_results") or []
    mapped_calls: List[Dict[str, Any]] = []
    mapped_obs: List[Dict[str, Any]] = []

    for i, tool_call in enumerate(raw_tool_calls):
        if not isinstance(tool_call, dict):
            continue
        call_id = tool_call.get("id") or f"call_{s_idx}_{i}"
        fn_name = (tool_call.get("name") or "bash").lower()
        params = (
            tool_call.get("parameters")
            or tool_call.get("arguments")
            or tool_call.get("input")
            or {}
        )
        if isinstance(params, str):
            try:
                params = json.loads(params)
            except json.JSONDecodeError:
                params = {"command": params}

        mapped_calls.append({
            "tool_call_id": call_id,
            "function_name": fn_name,
            "arguments": params if isinstance(params, dict) else {"value": str(params)},
        })

        if i < len(raw_tool_results):
            tr = raw_tool_results[i]
            tr_out = tr.get("output") if isinstance(tr, dict) else str(tr)
            mapped_obs.append({
                "source_call_id": call_id,
                "content": str(tr_out),
            })

    if mapped_calls:
        step["tool_calls"] = mapped_calls
    if mapped_obs:
        step["observation"] = {"results": mapped_obs}

    return step


def normalize_patronus_trajectory(record: Dict[str, Any]) -> Dict[str, Any]:
    """Convert a single PatronusAI trajectory dict into an ATIF-v1.8 dict."""
    traj_id = str(record["trajectory_id"]).strip()
    conv_raw = record["conversation"]
    conv = json.loads(conv_raw) if isinstance(conv_raw, str) else conv_raw
    steps = [normalize_patronus_turn(s_idx, turn) for s_idx, turn in enumerate(conv, start=1)]

    return {
        "schema_version": "ATIF-v1.8",
        "session_id": traj_id,
        "agent": {
            "name": "claude-opus-4-5-20251101", # from hf
            "version": "1.0",
            "model_name": "trace-eval",
        },
        "steps": steps,
    }
