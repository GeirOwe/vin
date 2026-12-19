from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    bruker_id: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    bruker_id: str


class MeResponse(BaseModel):
    id: int
    bruker_id: str
