from typing import Optional
from pydantic import BaseModel


class PetCreate(BaseModel):
    name: str
    group: str
    image_url: str
    price: int
    attributes: list = []
    description: str = ""
    abilities: list = []
    stage: str = "I阶段"
    is_active: bool = True


class PetUpdate(BaseModel):
    name: Optional[str] = None
    group: Optional[str] = None
    image_url: Optional[str] = None
    price: Optional[int] = None
    attributes: Optional[list] = None
    description: Optional[str] = None
    abilities: Optional[list] = None
    stage: Optional[str] = None
    is_active: Optional[bool] = None


class AnnouncementBody(BaseModel):
    content: str


class GroupColorUpdate(BaseModel):
    color: str


class GroupRename(BaseModel):
    new_name: str


class AdminAccountCreate(BaseModel):
    username: str
    password: str


class AdminAccountUpdate(BaseModel):
    password: str


class LoginRequest(BaseModel):
    username: str
    password: str


class MessageCreate(BaseModel):
    nickname: str
    content: str
    avatar_index: int = 0


class ReplyCreate(BaseModel):
    content: str
    nickname: str = ""
    avatar_url: str = ""
    parent_reply_id: int = 0
