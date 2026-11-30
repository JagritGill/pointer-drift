"""Bounded strict JSON input with exact decimal numbers and duplicate-key rejection."""
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import stat

MAX_BYTES = 2 * 1024 * 1024
MAX_NODES = 100_000
MAX_DEPTH = 64
MAX_STRING = 16_384
MAX_DECIMAL_EXPONENT = 999_999_999_999_999_999


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON object member')
        result[key] = value
    return result


def _number(text, convert):
    if len(text) > 128:
        raise ValueError('JSON number exceeds 128 characters')
    # Enforce the literal bound before Decimal can normalize or clamp it.
    _, marker, exponent = text.lower().partition('e')
    if marker and abs(int(exponent)) > MAX_DECIMAL_EXPONENT:
        raise ValueError('JSON exponent exceeds supported bounds')
    try:
        return convert(text)
    except InvalidOperation:
        raise ValueError('unsupported JSON number') from None


def _constant(_):
    raise ValueError('nonfinite JSON constant')


def validate_tree(value):
    pending = [(value, 0)]; seen = 0
    while pending:
        current, depth = pending.pop(); seen += 1
        if seen > MAX_NODES or depth > MAX_DEPTH:
            raise ValueError('JSON exceeds node or nesting limit')
        if isinstance(current, dict):
            for key, child in current.items():
                if not isinstance(key, str):
                    raise ValueError('JSON object keys must be strings')
                pending.extend(((key, depth + 1), (child, depth + 1)))
        elif isinstance(current, list):
            pending.extend((child, depth + 1) for child in current)
        elif isinstance(current, str):
            if len(current) > MAX_STRING or any(0xD800 <= ord(c) <= 0xDFFF for c in current):
                raise ValueError('unsupported JSON string length or surrogate')
        elif isinstance(current, Decimal):
            if not current.is_finite():
                raise ValueError('nonfinite JSON number')
        elif current is not None and type(current) not in (int, bool):
            raise ValueError('unsupported JSON value type')


def load_json(path):
    path = Path(path)
    if not path.is_file():
        raise ValueError('input must be a regular JSON file')
    with path.open('rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('input must be a regular JSON file')
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('JSON exceeds 2 MiB')
    try:
        result = json.loads(data.decode('utf-8'), object_pairs_hook=_pairs,
                            parse_int=lambda s: _number(s, int),
                            parse_float=lambda s: _number(s, Decimal), parse_constant=_constant)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('invalid UTF-8 JSON or parser nesting') from None
    validate_tree(result)
    return result


def same_value(left, right):
    """JSON structural equality: numbers exact; booleans not numbers; object order ignored."""
    if type(left) in (int, Decimal) and type(right) in (int, Decimal):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(same_value(v, right[k]) for k, v in left.items())
    if isinstance(left, list):
        return len(left) == len(right) and all(same_value(a, b) for a, b in zip(left, right))
    return left == right
