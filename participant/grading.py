"""Offline replay classification only. Never used to approve hardware commands."""
from common import require


def severity(errors):
    """Only an isolated initial mismatch qualifies for human review."""
    require(isinstance(errors, list) and all(isinstance(e, dict) and e.get('code') for e in errors),
            '无效的动作检查记录。')
    if not errors:
        return 'PASS'
    if len(errors) == 1 and errors[0]['code'] == 'TRANSITION_LIMIT':
        return 'REVIEW'
    return 'FAIL'


def grade_actions(actions, state, profile):
    from activelab_check.guards import validate_actions
    require(profile['joint_bounds_mdeg'] is not None, '缺少关节绝对限位，无法完成离线检查。')
    result = validate_actions(actions, state, profile)
    if severity(result['errors']) == 'REVIEW':
        # The strict guard stops at the join. Check every raw target and all
        # intra-chunk jumps independently, without constructing an unbounded
        # transition, clipping a prediction, or changing the original verdict.
        chunk = validate_actions(actions, actions[0], profile)
        result['joint_limits'] = chunk['joint_limits']
        if not chunk['ok']:
            result['errors'] = chunk['errors'] + result['errors']
    result['severity'] = severity(result['errors'])
    return result


def summary(records, expected=48, *, error=None, debug=False):
    """Keep the strict pass count separate from warnings and failures."""
    totals = dict(valid=0, review=0, failed=0)
    for row in records:
        grade = severity(row['errors'])
        require(row.get('severity') == grade and row['ok'] is (grade == 'PASS'),
                '动作分级与检查记录不一致。')
        key = {'PASS': 'valid', 'REVIEW': 'review', 'FAIL': 'failed'}[grade]
        totals[key] += 1
    verdict = 'DEBUG_OK' if debug else 'SMOKE_OK'
    if error is not None or len(records) != expected or totals['failed']:
        verdict = 'REJECTED'
    elif totals['review']:
        verdict = 'REVIEW'
    return dict(totals, verdict=verdict)
