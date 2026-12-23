from typing import Any, Literal
from pydantic import BaseModel, Field, model_validator

class Step(BaseModel):
    id: str = Field(pattern=r"^[a-z][a-z0-9_-]{0,47}$")
    title: str = Field(min_length=1, max_length=120)
    tool: str
    args: dict[str, Any] = Field(default_factory=dict)
    depends_on: list[str] = Field(default_factory=list, max_length=16)
    condition: dict[str, Any] | None = None

class Plan(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    steps: list[Step] = Field(min_length=1, max_length=24)

    @model_validator(mode="after")
    def graph_is_valid(self):
        ids = {s.id for s in self.steps}
        if len(ids) != len(self.steps):
            raise ValueError("duplicate step IDs")
        remaining = {s.id: set(s.depends_on) for s in self.steps}
        if any(not deps <= ids for deps in remaining.values()):
            raise ValueError("unknown dependency")
        done: set[str] = set()
        while remaining:
            ready = [k for k, deps in remaining.items() if deps <= done]
            if not ready:
                raise ValueError("cyclic dependencies")
            for k in ready:
                done.add(k)
                del remaining[k]
        return self

class Decision(BaseModel):
    action: Literal["approve", "reject", "cancel"]

class RunInput(BaseModel):
    objective: str = Field(min_length=4, max_length=4000)
    idempotency_key: str = Field(min_length=8, max_length=100)
    max_steps: int = Field(default=24, ge=1, le=24)
    max_tokens: int = Field(default=6000, ge=100, le=50000)
