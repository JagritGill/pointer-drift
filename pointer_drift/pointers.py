"""Ordinary JSON Pointer tokens and read-only resolution."""
import re


def tokens(pointer):
    if not isinstance(pointer, str) or len(pointer) > 1024:
        raise ValueError('pointer must be a string of at most 1024 characters')
    if pointer == '':
        return ()
    if not pointer.startswith('/') or re.search(r'~(?![01])', pointer):
        raise ValueError('invalid ordinary JSON Pointer syntax')
    parts = pointer[1:].split('/')
    if len(parts) > 64:
        raise ValueError('pointer exceeds 64 tokens')
    return tuple(part.replace('~1', '/').replace('~0', '~') for part in parts)


def encode(parts):
    return ''.join('/' + part.replace('~', '~0').replace('/', '~1') for part in parts)


def array_index(token, size):
    if not re.fullmatch(r'0|[1-9][0-9]*', token):
        return None
    # Avoid constructing an enormous integer for an obviously out-of-range token.
    if len(token) > len(str(size)):
        return None
    number = int(token)
    return number if number < size else None


def resolve(value, parts, *, arrays=True):
    """Return (value, None) or (None, reason); a resolved JSON null is not failure."""
    for part in parts:
        if isinstance(value, dict):
            if part not in value:
                return None, 'missing_member'
            value = value[part]
        elif isinstance(value, list):
            if not arrays:
                return None, 'untracked_array'
            index = array_index(part, len(value))
            if index is None:
                return None, 'unresolved_index'
            value = value[index]
        else:
            return None, 'not_container'
    return value, None
