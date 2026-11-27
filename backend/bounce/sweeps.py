"""参考扫档组的撤出/恢复、荐档失效与用档快照。"""

from fastapi import HTTPException

from .constants import INVALIDATED_STATES, MIN_SWEEP_GROUPS

# 未撤出训练的参考扫档落点（荐档拟合的唯一数据来源）。
ACTIVE_REFERENCE_SQL = '''
    SELECT o.* FROM feed_observations o
    WHERE o.profile_code IS NULL
      AND NOT EXISTS (SELECT 1 FROM sweep_withdrawals w WHERE w.sweep_code = o.sweep_code)
    ORDER BY o.code
'''


def _coerce_group(row):
    if row is None:
        return None
    group = dict(row)
    group['withdrawn'] = bool(group.get('withdrawn'))
    return group


def list_groups(db):
    rows = db.all(
        '''SELECT o.sweep_code, COUNT(*) AS ball_count,
                  MIN(o.rpm) AS rpm, MIN(o.tilt) AS tilt,
                  MIN(o.mount_point) AS mount_point, MIN(o.feed) AS feed,
                  MIN(o.recorded_at) AS recorded_at,
                  MAX(CASE WHEN w.sweep_code IS NULL THEN 0 ELSE 1 END) AS withdrawn,
                  MAX(w.withdrawn_by) AS withdrawn_by,
                  MAX(w.withdrawn_at) AS withdrawn_at,
                  MAX(w.reason) AS reason
           FROM feed_observations o
           LEFT JOIN sweep_withdrawals w ON w.sweep_code = o.sweep_code
           WHERE o.profile_code IS NULL
           GROUP BY o.sweep_code
           ORDER BY o.sweep_code''',
    )
    return [_coerce_group(row) for row in rows]


def group_or_404(db, sweep_code):
    group = db.one(
        '''SELECT o.sweep_code, COUNT(*) AS ball_count,
                  MAX(CASE WHEN w.sweep_code IS NULL THEN 0 ELSE 1 END) AS withdrawn,
                  MAX(w.withdrawn_by) AS withdrawn_by,
                  MAX(w.withdrawn_at) AS withdrawn_at,
                  MAX(w.reason) AS reason
           FROM feed_observations o
           LEFT JOIN sweep_withdrawals w ON w.sweep_code = o.sweep_code
           WHERE o.profile_code IS NULL AND o.sweep_code = %s
           GROUP BY o.sweep_code''',
        (sweep_code,),
    )
    if group is None:
        raise HTTPException(404, '参考扫档组不存在。')
    return _coerce_group(group)


def observations_of(db, sweep_code):
    return db.all(
        '''SELECT * FROM feed_observations
           WHERE profile_code IS NULL AND sweep_code = %s ORDER BY code''',
        (sweep_code,),
    )


def coverage(db):
    groups = list_groups(db)
    withdrawn = sum(1 for group in groups if group['withdrawn'])
    active = len(groups) - withdrawn
    insufficient = active < MIN_SWEEP_GROUPS
    return {
        'sweeps': len(groups),
        'total_sweeps': len(groups),
        'sweep_groups': len(groups),
        'active_sweeps': active,
        'active_sweep_count': active,
        'active_count': active,
        'remaining_sweeps': active,
        'remaining_groups': active,
        'available_sweeps': active,
        'withdrawn_sweeps': withdrawn,
        'withdrawn_count': withdrawn,
        'minimum_sweeps': MIN_SWEEP_GROUPS,
        'minimum_groups': MIN_SWEEP_GROUPS,
        'insufficient_samples': insufficient,
        'missing_samples': insufficient,
        'sample_shortage': insufficient,
    }


def invalidate_undelivered(db, reason):
    """数据基础变化后，所有算完但尚未交接交付的草稿/锁定档一律失效。"""
    state_marks = ','.join(['%s'] * len(INVALIDATED_STATES))
    targets = db.all(
        f'''SELECT code FROM dial_profiles
            WHERE stale = 0 AND state IN ({state_marks}) ORDER BY code''',
        tuple(str(state) for state in INVALIDATED_STATES),
    )
    codes = [row['code'] for row in targets]
    if codes:
        marks = ','.join(['%s'] * len(codes))
        params = (reason, *codes)
        try:
            db.execute(
                f'''UPDATE dial_profiles
                    SET stale = 1, state = 'stale', invalidated_at = CURRENT_TIMESTAMP,
                        stale_reason = %s
                    WHERE code IN ({marks})''',
                params,
            )
        except Exception:
            # 旧库的 state CHECK 尚未扩展时退化为只写失效标记；
            # storage.profile_json 仍会对外呈现 state='stale'。
            db.execute(
                f'''UPDATE dial_profiles
                    SET stale = 1, invalidated_at = CURRENT_TIMESTAMP, stale_reason = %s
                    WHERE code IN ({marks})''',
                params,
            )
    return codes


def withdraw(db, sweep_code, actor, reason=None):
    group = group_or_404(db, sweep_code)
    if not group['withdrawn']:
        db.execute(
            'INSERT INTO sweep_withdrawals (sweep_code, reason, withdrawn_by) VALUES (%s, %s, %s)',
            (sweep_code, (reason or None), actor),
        )
    message = f'参考扫档 {sweep_code} 已撤出训练，基于旧扫档算出的未交付荐档均已失效，请重新搜索荐档。'
    invalidated = invalidate_undelivered(db, message)
    result = coverage(db)
    result.update({
        'sweep_code': sweep_code,
        'withdrawn': True,
        'sweep': group_or_404(db, sweep_code),
        'invalidated_profiles': invalidated,
        'invalidated_count': len(invalidated),
    })
    return result


def restore(db, sweep_code):
    group_or_404(db, sweep_code)
    db.execute('DELETE FROM sweep_withdrawals WHERE sweep_code = %s', (sweep_code,))
    result = coverage(db)
    result.update({'sweep_code': sweep_code, 'withdrawn': False,
                   'sweep': group_or_404(db, sweep_code)})
    return result


def save_profile_sweeps(db, profile_code, sweep_codes):
    codes = sorted(set(sweep_codes))
    db.execute('DELETE FROM profile_sweeps WHERE profile_code = %s', (profile_code,))
    for sweep_code in codes:
        db.execute(
            'INSERT IGNORE INTO profile_sweeps (profile_code, sweep_code) VALUES (%s, %s)',
            (profile_code, sweep_code),
        )
    return codes


def profile_sweep_codes(db, profile_code):
    rows = db.all(
        'SELECT sweep_code FROM profile_sweeps WHERE profile_code = %s ORDER BY sweep_code',
        (profile_code,),
    )
    return [row['sweep_code'] for row in rows]


def sweeps_for_profiles(db, profile_codes):
    codes = list(profile_codes)
    if not codes:
        return {}
    marks = ','.join(['%s'] * len(codes))
    rows = db.all(
        f'''SELECT profile_code, sweep_code FROM profile_sweeps
            WHERE profile_code IN ({marks}) ORDER BY sweep_code''',
        tuple(codes),
    )
    mapping = {code: [] for code in codes}
    for row in rows:
        mapping[row['profile_code']].append(row['sweep_code'])
    return mapping
