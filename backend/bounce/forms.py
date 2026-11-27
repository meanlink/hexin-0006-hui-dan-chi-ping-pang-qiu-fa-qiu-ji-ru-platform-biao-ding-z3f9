from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from .constants import Feed, Mount


class Suggestion(BaseModel):
    training_group: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]
    mount_point: Mount
    feed: Feed


class Landing(BaseModel):
    observed_x: float = Field(ge=-20, le=170, allow_inf_nan=False)
    observed_y: float = Field(ge=-100, le=100, allow_inf_nan=False)


class Handover(BaseModel):
    coach: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]
