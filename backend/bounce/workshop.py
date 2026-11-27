from fastapi import HTTPException

from infra.db import tx

from .constants import ProfileState
from .court import clear_for_machine, in_zone, validate_repeats
from .forest import InsufficientSamples, fit, suggest
from .sweeps import ACTIVE_REFERENCE_SQL, save_profile_sweeps
from .storage import code_with, fetch_profile, fetch_zone, profile_detail, trials


def _stale_conflict(profile):
    if profile.get('stale') or profile['state'] in (ProfileState.STALE, ProfileState.INVALID):
        raise HTTPException(
            409,
            '这份荐档因参考扫档撤出已经失效，不能继续使用，请重新搜索并生成新荐档。',
        )


def generate(payload):
    with tx() as db:
        code = payload['code']
        if db.one('SELECT code FROM dial_profiles WHERE code=%s', (code,)):
            # 中断恢复后同一任务重跑：接回原草稿，绝不重复生成。
            return profile_detail(db, code)
        zone = fetch_zone(db, payload['zone'])
        rows = db.all(ACTIVE_REFERENCE_SQL)
        try:
            model, mae, sweep_count = fit(rows)
        except InsufficientSamples as error:
            shortage = HTTPException(409, str(error))
            shortage.error_code = error.code
            shortage.count = error.count
            raise shortage from error
        result = suggest(model, zone, payload['mount_point'], payload['feed'])
        if result is None:
            raise HTTPException(409, '当前机位与发球方式没有可达目标区的安全档位，请换机位。')
        rpm, tilt, x, y = result
        used_sweeps = sorted({row['sweep_code'] for row in rows})
        db.execute(
            '''INSERT INTO dial_profiles
               (code,zone_code,training_group,rpm,tilt,mount_point,feed,predicted_x,predicted_y,
                mae_x,mae_y,sweep_count,state,proposed_by,request_key)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
            (code, zone['code'], payload['training_group'], rpm, tilt, payload['mount_point'],
             payload['feed'], x, y, *mae, sweep_count, ProfileState.DRAFT, payload['actor'],
             payload.get('request_key')),
        )
        save_profile_sweeps(db, code, used_sweeps)
        return profile_detail(db, code)


def add_trial(db, code, form):
    profile = fetch_profile(db, code, lock=True)
    _stale_conflict(profile)
    if profile['state'] != ProfileState.DRAFT:
        raise HTTPException(409, '重复球只能登记在待标定的预设下。')
    trial = code_with('FT')
    db.execute(
        '''INSERT INTO feed_observations
           (code,profile_code,sweep_code,rpm,tilt,mount_point,feed,observed_x,observed_y)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)''',
        (trial, code, code, profile['rpm'], profile['tilt'], profile['mount_point'], profile['feed'],
         form.observed_x, form.observed_y),
    )
    return db.one('SELECT * FROM feed_observations WHERE code=%s', (trial,))


def lock_profile(db, code, actor):
    profile = fetch_profile(db, code, lock=True)
    _stale_conflict(profile)
    if profile['state'] != ProfileState.DRAFT:
        raise HTTPException(409, '只能锁定待标定的预设。')
    zone = fetch_zone(db, profile['zone_code'], lock=True)
    if not clear_for_machine(profile['rpm'], profile['tilt'], profile['mount_point']):
        raise HTTPException(409, '机位与俯仰角闯入发球头的限位区域。')
    if not in_zone(zone, profile['predicted_x'], profile['predicted_y']):
        raise HTTPException(409, '标定预测不在当前目标区。')
    validate_repeats(trials(db, code, fresh=True), zone)
    active = db.one(
        '''SELECT code FROM dial_profiles
           WHERE zone_code=%s AND training_group=%s AND state IN ('locked','handed') LIMIT 1''',
        (zone['code'], profile['training_group']),
    )
    if active:
        raise HTTPException(409, '同组同区已有生效预设，请先退役旧档。')
    db.execute('UPDATE dial_profiles SET state=%s,locked_by=%s,locked_at=CURRENT_TIMESTAMP WHERE code=%s',
               (ProfileState.LOCKED, actor, code))
    return fetch_profile(db, code)


def handover(db, code, coach):
    profile = fetch_profile(db, code, lock=True)
    _stale_conflict(profile)
    if profile['state'] != ProfileState.LOCKED:
        raise HTTPException(409, '当前预设尚未锁定或已交给教练。')
    db.execute('UPDATE dial_profiles SET state=%s,received_by=%s,received_at=CURRENT_TIMESTAMP WHERE code=%s',
               (ProfileState.HANDED, coach, code))
    return fetch_profile(db, code)


def retire(db, code):
    profile = fetch_profile(db, code, lock=True)
    if profile['state'] == ProfileState.RETIRED:
        raise HTTPException(409, '预设已退役。')
    db.execute('UPDATE dial_profiles SET state=%s WHERE code=%s', (ProfileState.RETIRED, code))
    return fetch_profile(db, code)
