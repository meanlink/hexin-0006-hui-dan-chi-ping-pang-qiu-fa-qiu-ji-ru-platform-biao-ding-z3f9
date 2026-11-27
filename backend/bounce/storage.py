from secrets import token_hex

from fastapi import HTTPException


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
        f'''SELECT o.* FROM feed_observations o JOIN dial_profiles p ON o.profile_code=p.code
           WHERE o.profile_code=%s {filter_sql} ORDER BY o.recorded_at DESC,o.code''',
        (code,),
    )


def profile_detail(db, code):
    return {'profile': fetch_profile(db, code), 'observations': trials(db, code)}
