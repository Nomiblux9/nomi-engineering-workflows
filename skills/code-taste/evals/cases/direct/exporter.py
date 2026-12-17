def export(rows, fmt="text"):
    if fmt == "text":
        return "\n".join(" ".join(row) for row in rows)
    raise ValueError(fmt)
