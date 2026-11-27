import hashlib
from typing import Annotated

from fastapi import APIRouter, Depends, Request

from bounce import sweeps, workshop
from bounce.forms import Handover, Landing, Suggestion, SweepUpdate, WithdrawSweep
from bounce.seed import seed
from bounce.storage import (
    code_with,
    fetch_zone,
    list_profiles,
    observation_json,
    profile_detail,
)
from infra.auth import access
from infra.db import tx
from infra.queue import enqueue, find_by_fingerprint, find_idempotent, find_job_by_code
from infra.queue import job_state, remember_request
from infra.roles import JobState

router = APIRouter()
JOBS = {'bounce-tune': workshop.generate}
Reader = Annotated[dict, Depends(access())]
Operator = Annotated[dict, Depends(access('operator', 'admin'))]
Supervisor = Annotated[dict, Depends(access('admin'))]


def _norm_key(request: Request, form: Suggestion):
    key = (
        form.request_key
        or form.idempotency_key
        or form.client_request_id
        or request.headers.get('idempotency-key')
        or request.headers.get('x-request-key')
        or request.headers.get('x-idempotency-key')
    )
    if key and len(key) > 80:
        key = hashlib.sha256(key.encode('utf-8')).hexdigest()
    return key


def _suggest_payload(form: Suggestion, zone_code, actor, profile_code, request_key):
    data = form.model_dump(mode='json', exclude={'request_key', 'idempotency_key',
                                                 'client_request_id', 'code', 'profile_code'})
    return {**data, 'code': profile_code, 'zone': zone_code, 'actor': actor,
            'request_key': request_key}


def _start_job(*, form, zone_code, actor, profile_code, request_key, fingerprint):
    payload = _suggest_payload(form, zone_code, actor, profile_code, request_key)
    job_id = enqueue('bounce-tune', payload)
    remember_request(actor=actor, request_key=request_key, fingerprint=fingerprint,
                     job_id=job_id, code=profile_code)
    return {'id': job_id, 'job_id': job_id, 'code': profile_code}


@router.get('/zones')
def zones(_user: Reader):
    with tx() as db:
        return db.all('SELECT * FROM court_zones ORDER BY code')


@router.get('/observations')
def observation_book(_user: Reader):
    with tx() as db:
        reference = db.one(
            '''SELECT COUNT(*) AS samples, COUNT(DISTINCT sweep_code) AS sweeps
               FROM feed_observations WHERE profile_code IS NULL''',
        )
        recent = db.all(
            '''SELECT o.*,
                      CAST(COALESCE(w.sweep_code IS NOT NULL, 0) AS UNSIGNED) AS withdrawn
               FROM feed_observations o
               LEFT JOIN sweep_withdrawals w ON w.sweep_code = o.sweep_code
               ORDER BY CASE WHEN o.profile_code IS NULL THEN 1 ELSE 0 END,
                        o.recorded_at DESC, o.code
               LIMIT 30''',
        )
        groups = sweeps.list_groups(db)
        reference_rows = db.all(
            'SELECT * FROM feed_observations WHERE profile_code IS NULL ORDER BY code',
        )
        by_sweep = {}
        for row in reference_rows:
            by_sweep.setdefault(row['sweep_code'], []).append(observation_json(row))
        for group in groups:
            group['observations'] = by_sweep.get(group['sweep_code'], [])
        coverage = sweeps.coverage(db)
        active_samples = sum(g['ball_count'] for g in groups if not g['withdrawn'])
        reference.update(coverage)
        reference['active_samples'] = active_samples
        reference['withdrawn_samples'] = reference['samples'] - active_samples
    return {
        'reference': reference,
        'recent': [observation_json(row) for row in recent],
        'sweeps': groups,
    }


@router.get('/sweeps')
def sweep_index(_user: Reader):
    with tx() as db:
        return sweeps.list_groups(db)


@router.get('/observations/sweeps')
@router.get('/reference/sweeps')
def sweep_book(_user: Reader):
    with tx() as db:
        groups = sweeps.list_groups(db)
        cov = sweeps.coverage(db)
        # 展开覆盖统计后再放 sweeps 列表，避免 coverage 的 sweeps 计数字段覆盖列表。
        return {**cov, 'sweeps': groups, 'groups': groups, 'reference': cov}


@router.get('/sweeps/{sweep_code}')
@router.get('/observations/sweeps/{sweep_code}')
@router.get('/reference/sweeps/{sweep_code}')
def sweep_detail(sweep_code: str, _user: Reader):
    with tx() as db:
        group = sweeps.group_or_404(db, sweep_code)
        group['observations'] = [
            observation_json(row) for row in sweeps.observations_of(db, sweep_code)
        ]
        return group


def _withdraw(sweep_code, user, form):
    reason = form.reason if isinstance(form, WithdrawSweep) else None
    with tx() as db:
        return sweeps.withdraw(db, sweep_code, user['email'], reason)


@router.post('/sweeps/{sweep_code}/withdraw')
@router.post('/observations/sweeps/{sweep_code}/withdraw')
@router.post('/observations/{sweep_code}/withdraw')
@router.post('/reference/sweeps/{sweep_code}/withdraw')
def withdraw_sweep(sweep_code: str, user: Supervisor, form: WithdrawSweep | None = None):
    return _withdraw(sweep_code, user, form)


@router.post('/sweeps/withdraw')
def withdraw_sweep_by_body(body: SweepUpdate, user: Supervisor):
    code = body.sweep_code or body.code
    if not code:
        from fastapi import HTTPException
        raise HTTPException(422, '请在请求中提供要撤出的 sweep_code。')
    form = WithdrawSweep(reason=body.reason)
    return _withdraw(code, user, form)


@router.delete('/sweeps/{sweep_code}')
def delete_sweep_from_training(sweep_code: str, user: Supervisor):
    # DELETE 语义对应“从在训集合移除”，原始落点保留，等同撤出。
    return _withdraw(sweep_code, user, None)


@router.patch('/sweeps/{sweep_code}')
def update_sweep(sweep_code: str, body: SweepUpdate, user: Supervisor):
    wants_withdrawn = body.withdrawn
    if wants_withdrawn is None and body.action:
        wants_withdrawn = body.action.strip().lower() in {'withdraw', 'withdrawn', 'remove', '撤出'}
    with tx() as db:
        if wants_withdrawn is False:
            return sweeps.restore(db, sweep_code)
        return sweeps.withdraw(db, sweep_code, user['email'], body.reason)


@router.post('/sweeps/{sweep_code}')
def post_sweep_action(sweep_code: str, body: SweepUpdate, user: Supervisor):
    if (body.action or '').strip().lower() in {'restore', 'restored', 'recover', '恢复'} or body.withdrawn is False:
        with tx() as db:
            return sweeps.restore(db, sweep_code)
    return _withdraw(sweep_code, user, WithdrawSweep(reason=body.reason))


@router.post('/sweeps/{sweep_code}/restore')
@router.post('/observations/sweeps/{sweep_code}/restore')
@router.post('/reference/sweeps/{sweep_code}/restore')
def restore_sweep(sweep_code: str, _user: Supervisor):
    with tx() as db:
        return sweeps.restore(db, sweep_code)


@router.get('/profiles')
def profiles(_user: Reader):
    with tx() as db:
        return list_profiles(db)


@router.get('/profiles/{code}')
def view_profile(code: str, _user: Reader):
    with tx() as db:
        return profile_detail(db, code)


@router.get('/profiles/{code}/sweeps')
def view_profile_sweeps(code: str, _user: Reader):
    with tx() as db:
        detail = profile_detail(db, code)
        return {'profile_code': code, 'code': code,
                'sweeps': detail['sweeps'], 'used_sweeps': detail['used_sweeps'],
                'count': len(detail['sweeps']), 'sweep_count': len(detail['sweeps'])}


@router.post('/zones/{code}/suggest', status_code=202)
def tune(code: str, form: Suggestion, request: Request, user: Operator):
    with tx() as db:
        fetch_zone(db, code)

    actor = user['email']
    idem_key = _norm_key(request, form)
    client_code = form.code or form.profile_code
    fingerprint = request_fingerprint_safe(actor, code, form)

    # 0) 调用方直接带回草稿码：同码重试绝不产生第二份草稿。
    if client_code:
        link = find_job_by_code(client_code)
        job = job_state(link['id']) if link else None
        if link and (not job or job.get('status') != JobState.FAILED):
            if idem_key:
                remember_request(actor=actor, request_key=idem_key, fingerprint=fingerprint,
                                 job_id=link['id'], code=client_code)
            return {'id': link['id'], 'job_id': link['id'], 'code': client_code, 'reattached': True}
        # 没有在途任务（或上次明确失败）：仍用调用方给定的同一草稿码发起；
        # 若草稿行已存在，worker 会接回而不是重复插入。
        return {**_start_job(form=form, zone_code=code, actor=actor,
                             profile_code=client_code, request_key=idem_key,
                             fingerprint=fingerprint), 'reattached': bool(link)}

    # 1) 幂等键：接回原请求（排队/计算中/已完成都返回同一任务）。
    if idem_key:
        saved = find_idempotent(actor, idem_key)
        if saved:
            job = job_state(saved['id'])
            if not job or job.get('status') != JobState.FAILED:
                return {'id': saved['id'], 'job_id': saved['id'], 'code': saved['code'], 'reattached': True}
            # 上次明确失败（如缺样）：允许用同一草稿码重新计算。
            return {**_start_job(form=form, zone_code=code, actor=actor,
                                 profile_code=saved['code'], request_key=idem_key,
                                 fingerprint=fingerprint), 'reattached': True}

    # 2) 无键重试：仅合并仍在排队/计算中的相同请求，避免并发双击产生重复草稿。
    #    已完成的请求不做隐式重放——之后同条件的再次搜索应得到新草稿（例如退役后重建）。
    saved = find_by_fingerprint(fingerprint)
    if saved:
        job = job_state(saved['id'])
        status = (job or {}).get('status')
        if status in (JobState.QUEUED, JobState.RUNNING):
            if idem_key:
                remember_request(actor=actor, request_key=idem_key, fingerprint=fingerprint,
                                 job_id=saved['id'], code=saved['code'])
            return {'id': saved['id'], 'job_id': saved['id'], 'code': saved['code'], 'reattached': True}
        # 已完成/失败/状态丢失：落到下面发起新计算，并刷新指纹指向。

    profile_code = code_with('DP')
    return _start_job(form=form, zone_code=code, actor=actor, profile_code=profile_code,
                      request_key=idem_key, fingerprint=fingerprint)


def request_fingerprint_safe(actor, zone_code, form):
    from infra.queue import request_fingerprint
    return request_fingerprint(actor, zone_code, form.model_dump(mode='json'))


@router.post('/profiles/{code}/trials', status_code=201)
def record_ball(code: str, form: Landing, user: Operator):
    with tx() as db:
        return workshop.add_trial(db, code, form)


@router.post('/profiles/{code}/lock')
def lock(code: str, user: Supervisor):
    with tx() as db:
        return workshop.lock_profile(db, code, user['email'])


@router.post('/profiles/{code}/handover')
def hand(code: str, form: Handover, _user: Operator):
    with tx() as db:
        return workshop.handover(db, code, form.coach)


@router.post('/profiles/{code}/retire')
def retire(code: str, _user: Supervisor):
    with tx() as db:
        return workshop.retire(db, code)
