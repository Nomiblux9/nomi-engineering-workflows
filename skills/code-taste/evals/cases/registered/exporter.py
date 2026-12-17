def _text(rows):
    return "\n".join(" ".join(row) for row in rows)


_FORMATS = {"text": _text}


def formats():
    return tuple(_FORMATS)


def export(rows, fmt="text"):
    if fmt not in _FORMATS:
        raise ValueError(fmt)
    return _FORMATS[fmt](rows)
