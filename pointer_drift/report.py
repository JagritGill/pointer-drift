import json


def render(report):
    s = report['summary']
    lines = [f"pointer-drift: watches={s['watches']} retained={s['retained']} retargeted={s['retargeted']} unresolved={s['unresolved']} invalid={s['invalid']}"]
    for row in report['watches']:
        lit = row['literal']
        equal = 'unknown' if lit['value_equal'] is None else str(lit['value_equal']).lower()
        lines.append(f"{row['name']}: literal={'resolved' if lit['after_resolved'] else 'unresolved'} binding={row['binding']} value_equal={equal} original={row['original_after']}")
        lines.append('  pointer=' + json.dumps(row['pointer'], ensure_ascii=True) +
                     ' suggestion=' + json.dumps(row['suggested_pointer'], ensure_ascii=True))
        if row['error']:
            lines.append(f"  invalid={row['error']['phase']}:{row['error']['code']}")
    lines.append(f"gate: exit={report['exit_code']}")
    return '\n'.join(lines) + '\n'
