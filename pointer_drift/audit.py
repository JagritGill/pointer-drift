"""Prove a single explicit array identity and object-member suffix for each watch."""
import re

from .loading import load_json, same_value, validate_tree
from .pointers import array_index, encode, resolve, tokens


def _plan(document):
    if not isinstance(document, dict) or set(document) != {'version', 'watches'}:
        raise ValueError('plan needs exactly version and watches')
    if type(document['version']) is not int or document['version'] != 1:
        raise ValueError('plan version must be integer 1')
    watches = document['watches']
    if not isinstance(watches, list) or not 1 <= len(watches) <= 64:
        raise ValueError('plan requires 1–64 watches')
    result = []; names = set()
    for watch in watches:
        if not isinstance(watch, dict) or set(watch) != {'name', 'pointer', 'array', 'id_key'}:
            raise ValueError('watch needs name, pointer, array and id_key')
        name = watch['name']
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,47}', name) or name in names:
            raise ValueError('watch names must be unique ASCII names of 1–48 characters')
        names.add(name)
        if not isinstance(watch['id_key'], str) or len(watch['id_key']) > 128:
            raise ValueError('id_key must be a literal object key up to 128 characters')
        pointer, anchor = tokens(watch['pointer']), tokens(watch['array'])
        if len(pointer) <= len(anchor) or pointer[:len(anchor)] != anchor:
            raise ValueError('watch pointer must select an element under its declared array')
        result.append((dict(watch), pointer, anchor))
    return result


def _identities(array, key):
    if not isinstance(array, list):
        return None, 'anchor_not_array'
    if len(array) > 10_000:
        return None, 'array_limit'
    result = {}
    for index, record in enumerate(array):
        if not isinstance(record, dict):
            return None, 'record_not_object'
        if key not in record:
            return None, 'missing_id'
        identity = record[key]
        if not isinstance(identity, str) or not 1 <= len(identity) <= 256:
            return None, 'invalid_id'
        if identity in result:
            return None, 'duplicate_id'
        result[identity] = index
    return result, None


def _watch(before, after, watch, pointer, anchor):
    old_value, old_error = resolve(before, pointer)
    new_value, new_error = resolve(after, pointer)
    row = {'name': watch['name'], 'pointer': watch['pointer'],
           'literal': {'before_resolved': old_error is None, 'after_resolved': new_error is None,
                       'after_reason': new_error,
                       'value_equal': same_value(old_value, new_value) if old_error is None and new_error is None else None},
           'binding': 'unknown', 'original_after': 'unknown', 'suggested_pointer': None, 'error': None}

    def invalid(phase, code):
        row['error'] = {'phase': phase, 'code': code}
        return row

    old_array, error = resolve(before, anchor, arrays=False)
    if error:
        return invalid('before_anchor', error)
    old_ids, error = _identities(old_array, watch['id_key'])
    if error:
        return invalid('before_anchor', error)
    index = array_index(pointer[len(anchor)], len(old_array))
    if index is None:
        return invalid('before_record', 'unresolved_index')
    suffix = pointer[len(anchor) + 1:]
    _, error = resolve(old_array[index], suffix, arrays=False)
    if error:
        return invalid('before_field', error)
    old_id = old_array[index][watch['id_key']]
    new_array, error = resolve(after, anchor, arrays=False)
    if error == 'untracked_array':
        return invalid('after_anchor', error)
    if error:
        row.update(binding='unresolved', original_after='anchor_unresolved')
        return row
    new_ids, error = _identities(new_array, watch['id_key'])
    if error:
        return invalid('after_anchor', error)
    # Check the literal suffix too: a new nested array cannot silently gain trust.
    if index < len(new_array):
        _, error = resolve(new_array[index], suffix, arrays=False)
        if error == 'untracked_array':
            return invalid('literal_field', error)
    if new_error is not None:
        row['binding'] = 'unresolved'
    else:
        row['binding'] = 'retained' if new_array[index][watch['id_key']] == old_id else 'retargeted'
    if old_id not in new_ids:
        row['original_after'] = 'record_removed'
        return row
    new_index = new_ids[old_id]
    _, error = resolve(new_array[new_index], suffix, arrays=False)
    if error == 'untracked_array':
        row['binding'] = 'unknown'
        return invalid('original_field', error)
    if error:
        row['original_after'] = 'field_removed'
        return row
    row['original_after'] = 'present'
    suggestion = encode((*anchor, str(new_index), *suffix))
    if suggestion != watch['pointer']:
        row['suggested_pointer'] = suggestion
    return row


def audit_snapshots(before, after, plan):
    """Internal pure audit of supported JSON trees; file API validates JSON encodings."""
    for value in (before, after, plan):
        validate_tree(value)
    results = [_watch(before, after, *item) for item in _plan(plan)]
    counts = {name: sum(row['binding'] == name and row['error'] is None for row in results)
              for name in ('retained', 'retargeted', 'unresolved')}
    counts['invalid'] = sum(row['error'] is not None for row in results)
    exit_code = 2 if counts['invalid'] else (1 if counts['retargeted'] or counts['unresolved'] else 0)
    return {'version': 1, 'summary': {'watches': len(results), **counts}, 'exit_code': exit_code, 'watches': results}


def audit_files(before_path, after_path, plan_path):
    """Read local snapshots/watch plan and return a report with no raw IDs or values."""
    return audit_snapshots(load_json(before_path), load_json(after_path), load_json(plan_path))
