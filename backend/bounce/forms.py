from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from .constants import Feed, Mount

RequestKey = Annotated[str, StringConstraints(strip_whitespace=True, max_length=80)]
ProfileCode = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r'^[A-Za-z0-9_-]{3,40}$')]


class Suggestion(BaseModel):
    training_group: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
    mount_point: Mount
    feed: Feed
    # 重试/中断恢复时带回同一请求键，服务端据此接回原任务与原草稿。
    request_key: RequestKey | None = None
    idempotency_key: RequestKey | None = None
    client_request_id: RequestKey | None = None
    # 也允许调用方直接给出草稿码；重复提交同一码不会产生第二份草稿。
    code: ProfileCode | None = None
    profile_code: ProfileCode | None = None

    @field_validator('request_key', 'idempotency_key', 'client_request_id', mode='before')
    @classmethod
    def blank_key_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value


class WithdrawSweep(BaseModel):
    reason: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=300)] = None


class SweepUpdate(BaseModel):
    # 兼容 PATCH {"withdrawn": true/false} 与 POST {"action": "withdraw|restore"} 两种写法。
    withdrawn: bool | None = None
    action: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=20)] = None
    reason: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=300)] = None
    # 兼容集合级端点 POST /sweeps/withdraw 在 body 里带扫档组号。
    sweep_code: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=18)] = None
    code: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=18)] = None


class Landing(BaseModel):
    observed_x: float = Field(ge=-20, le=170, allow_inf_nan=False)
    observed_y: float = Field(ge=-100, le=100, allow_inf_nan=False)


class Handover(BaseModel):
    coach: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
