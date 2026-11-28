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
    season: str = ""
    dex_number: str = ""
    source_url: str = ""
    portrait_url: str = ""
    stats: dict = {}
    height_weight: str = ""
    star_value: int = 0
    review_price: int = 0
    egg_group: str = ""
    category: str = "普通精灵"
    trait_name: str = ""
    trait_desc: str = ""
    egg_image: str = ""
    trait_icon: str = ""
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
    season: Optional[str] = None
    dex_number: Optional[str] = None
    source_url: Optional[str] = None
    portrait_url: Optional[str] = None
    stats: Optional[dict] = None
    height_weight: Optional[str] = None
    star_value: Optional[int] = None
    review_price: Optional[int] = None
    egg_group: Optional[str] = None
    category: Optional[str] = None
    trait_name: Optional[str] = None
    trait_desc: Optional[str] = None
    egg_image: Optional[str] = None
    trait_icon: Optional[str] = None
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
