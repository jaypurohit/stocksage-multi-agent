def extract_text(resp):
    """Pull plain text from an LLM response whose .content may be a string OR a
    list of content blocks (when the model uses extended thinking)."""
    content = resp.content
    if isinstance(content, str):
        return content
    parts = []
    for block in content:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(block.get("text", ""))
        elif isinstance(block, str):
            parts.append(block)
    return "\n".join(parts).strip()