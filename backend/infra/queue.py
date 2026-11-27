import hashlib
import json
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from redis import Redis

from infra.auth import access
from infra.config import REDIS_URL
from infra.roles import JobState
PENDING = "jobs:pending"
PROCESSING = "jobs:processing"
TTL = 24 * 60 * 60
redis = Redis.from_url(REDIS_URL, decode_responses=True, socket_connect_timeout=5)
router = APIRouter(prefix="/jobs")


def enqueue(kind, payload):
    job_id = uuid4().hex
    message = {"id": job_id, "kind": kind, "payload": payload}
    encoded = json.dumps(message, ensure_ascii=False)
    with redis.pipeline() as pipe:
        pipe.set(f"job:{job_id}", json.dumps({"id": job_id, "status": JobState.QUEUED}), ex=TTL)
        # 留存原始消息，中断/失败后的“重试”接回同一请求与同一草稿码。
        pipe.set(f"job:message:{job_id}", encoded, ex=TTL)
        pipe.lpush(PENDING, encoded)
        pipe.execute()
    return job_id


def requeue_job(job_id):
    """用原消息、原任务 id 重新入队；消息不存在或已过期返回 None。"""
    raw = redis.get(f"job:message:{job_id}")
    if not raw:
        return None
    message = json.loads(raw)
    message["id"] = job_id
    encoded = json.dumps(message, ensure_ascii=False)
    state(job_id, JobState.QUEUED)
    redis.lpush(PENDING, encoded)
    return message


def state(job_id, status, **data):
    row = {"id": job_id, "status": status, "state": status, **data}
    redis.set(f"job:{job_id}", json.dumps(row, ensure_ascii=False, allow_nan=False), ex=TTL)


def job_state(job_id):
    raw = redis.get(f"job:{job_id}")
    return json.loads(raw) if raw else None


def request_fingerprint(actor, zone, form):
    material = json.dumps(
        [actor, zone, form.get("training_group"), str(form.get("mount_point")), str(form.get("feed"))],
        ensure_ascii=False, sort_keys=True,
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _idem_key(actor, key):
    return "suggest:idem:" + hashlib.sha256(f"{actor}:{key}".encode("utf-8")).hexdigest()


def _finger_key(fingerprint):
    return f"suggest:finger:{fingerprint}"


def _code_key(code):
    return f"suggest:code:{code}"


def remember_request(*, actor, request_key, fingerprint, job_id, code):
    blob = json.dumps({"id": job_id, "code": code, "fingerprint": fingerprint}, ensure_ascii=False)
    with redis.pipeline() as pipe:
        if request_key:
            pipe.set(_idem_key(actor, request_key), blob, ex=TTL)
        pipe.set(_finger_key(fingerprint), blob, ex=TTL)
        pipe.set(_code_key(code), job_id, ex=TTL)
        pipe.execute()


def find_idempotent(actor, request_key):
    raw = redis.get(_idem_key(actor, request_key))
    return json.loads(raw) if raw else None


def find_by_fingerprint(fingerprint):
    raw = redis.get(_finger_key(fingerprint))
    return json.loads(raw) if raw else None


def find_job_by_code(code):
    job_id = redis.get(_code_key(code))
    if not job_id:
        return None
    return {"id": job_id, "code": code}


def retarget_request(actor, request_key, fingerprint, job_id, code):
    """同一幂等键在上次任务明确失败后允许重新计算，指向新任务。"""
    remember_request(actor=actor, request_key=request_key, fingerprint=fingerprint,
                     job_id=job_id, code=code)


@router.get("/{job_id}")
def read(job_id: str, user=Depends(access())):
    result = redis.get(f"job:{job_id}")
    if not result:
        raise HTTPException(404, "任务不存在或已过期")
    return json.loads(result)


@router.post("/{job_id}/retry")
def retry(job_id: str, user=Depends(access("operator", "admin"))):
    if not redis.get(f"job:{job_id}"):
        raise HTTPException(404, "任务不存在或已过期")
    message = requeue_job(job_id)
    if message is None:
        raise HTTPException(409, "原请求内容已过期，请重新提交搜索")
    code = message.get("payload", {}).get("code")
    return {"id": job_id, "job_id": job_id, "code": code,
            "status": JobState.QUEUED, "state": JobState.QUEUED, "reattached": True}
