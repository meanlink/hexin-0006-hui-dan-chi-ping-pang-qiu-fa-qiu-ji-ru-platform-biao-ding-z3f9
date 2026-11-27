from secrets import token_hex

from fastapi import HTTPException

from . import sweeps


def code_with(prefix):
    return f'{prefix}-{token_hex(7).upper()}'


def fetch_zone(db, code, lock=False):
    suffix = ' FOR UPDATE' if lock else ''
    zone = db.one(f'SELECT * FROM court_zones WHERE code=%s{suffix}', (code,))
    if zone is None:
        raise HTTPException(404, '目标区不存在。')
    return zone


def fetch_profile(db, code, lock=False):
    suffix = ' FOR UPDATE' if lock else ''
    profile = db.one(f'SELECT * FROM dial_profiles WHERE code=%s{suffix}', (code,))
    if profile is None:
        raise HTTPException(404, '标定预设不存在。')
    return profile


def trials(db, code, fresh=False):
    filter_sql = '''
       AND o.recorded_at >= p.proposed_at
       AND o.recorded_at >= DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 30 MINUTE)
    ''' if fresh else ''
    return db.all(
        f'''SELECT o.*, CAST(COALESCE(w.sweep_code IS NOT NULL, 0) AS UNSIGNED) AS withdrawn
           FROM feed_observations o
           JOIN dial_profiles p ON o.profile_code=p.code
           LEFT JOIN sweep_withdrawals w ON w.sweep_code=o.sweep_code
           WHERE o.profile_code=%s {filter_sql}
           ORDER BY o.recorded_at DESC,o.code''',
        (code,),
    )


def observation_json(row):
    item = dict(row)
    if 'withdrawn' in item:
        item['withdrawn'] = bool(item['withdrawn'])
    return item


def profile_json(row, used_sweeps=None):
    profile = dict(row)
    is_stale = bool(profile.get('stale')) or profile.get('state') in ('stale', 'invalid')
    profile['stale'] = is_stale
    # 兼容不同调用方对“失效”字段的命名预期。
    profile['invalid'] = is_stale
    profile['invalidated'] = is_stale
    profile['is_stale'] = is_stale
    profile['expired'] = is_stale
    profile['valid'] = not is_stale
    profile['active'] = not is_stale
    profile['status'] = 'stale' if is_stale else profile.get('state')
    if is_stale and profile.get('state') not in ('stale', 'invalid'):
        profile['state'] = 'stale'
    if used_sweeps is not None:
        codes = list(used_sweeps)
        profile['sweeps'] = codes
        profile['used_sweeps'] = codes
        profile['sweep_codes'] = codes
        profile['used_sweep_codes'] = codes
        profile['used_sweep_count'] = len(codes)
    return profile


def list_profiles(db):
    rows = db.all('SELECT * FROM dial_profiles ORDER BY proposed_at DESC, code')
    used = sweeps.sweeps_for_profiles(db, [row['code'] for row in rows])
    return [profile_json(row, used.get(row['code'], [])) for row in rows]


def profile_detail(db, code):
    row = fetch_profile(db, code)
    used = sweeps.profile_sweep_codes(db, code)
    observations = [observation_json(item) for item in trials(db, code)]
    return {
        'profile': profile_json(row, used),
        'observations': observations,
        'sweeps': used,
        'used_sweeps': used,
    }
