from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, func
from database import Base


class Pet(Base):
    __tablename__ = "pets"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    group = Column(String(50), nullable=False)
    image_url = Column(String(255), nullable=False)
    price = Column(Integer, nullable=False)
    attributes = Column(Text, default="[]")
    description = Column(Text, default="")
    abilities = Column(Text, default="[]")
    stage = Column(String(20), nullable=False, default="I阶段")
    season = Column(String(20), default="")
    dex_number = Column(String(10), default="")
    source_url = Column(String(255), default="")
    portrait_url = Column(String(255), default="")
    stats = Column(Text, default="{}")
    height_weight = Column(String(50), default="")
    star_value = Column(Integer, default=0)
    review_price = Column(Integer, default=0)
    egg_group = Column(String(50), default="")
    category = Column(String(20), default="普通精灵")
    trait_name = Column(String(50), default="")
    trait_desc = Column(Text, default="")
    egg_image = Column(String(255), default="")
    trait_icon = Column(String(255), default="")
    is_active = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())


class Announcement(Base):
    __tablename__ = "announcement"
    id = Column(Integer, primary_key=True, autoincrement=True)
    content = Column(Text, default="")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class GroupColor(Base):
    __tablename__ = "group_colors"
    id = Column(Integer, primary_key=True, autoincrement=True)
    group_name = Column(String(50), nullable=False, unique=True)
    color = Column(String(20), nullable=False, default="#6B7280")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AdminAccount(Base):
    __tablename__ = "admin_accounts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), nullable=False, unique=True)
    password = Column(String(100), nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, autoincrement=True)
    nickname = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    avatar_index = Column(Integer, default=0)
    ip_address = Column(String(50), default="")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())


class MessageReply(Base):
    __tablename__ = "message_replies"
    id = Column(Integer, primary_key=True, autoincrement=True)
    message_id = Column(Integer, nullable=False)
    parent_reply_id = Column(Integer, default=0)
    content = Column(Text, nullable=False)
    admin_user = Column(String(50), default="")
    nickname = Column(String(50), default="")
    avatar_url = Column(String(255), default="")
    created_at = Column(DateTime, default=func.now())


class MessageAvatar(Base):
    __tablename__ = "message_avatars"
    id = Column(Integer, primary_key=True, autoincrement=True)
    url = Column(String(255), nullable=False)
    name = Column(String(50), default="自定义")
    created_at = Column(DateTime, default=func.now())


class SiteConfig(Base):
    __tablename__ = "site_config"
    key = Column(String(100), primary_key=True)
    value = Column(Text, default="")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    admin_user = Column(String(50), default="")
    action = Column(String(50), nullable=False)
    target_type = Column(String(50), default="")
    target_id = Column(Integer, default=0)
    detail = Column(Text, default="")
    ip_address = Column(String(50), default="")
    created_at = Column(DateTime, default=func.now())


class UploadedImage(Base):
    __tablename__ = "uploaded_images"
    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False)
    original_name = Column(String(255), default="")
    url = Column(String(255), nullable=False)
    file_size = Column(Integer, default=0)
    file_type = Column(String(50), default="")
    width = Column(Integer, default=0)
    height = Column(Integer, default=0)
    uploaded_by = Column(String(50), default="")
    related_type = Column(String(50), default="")
    related_id = Column(Integer, default=0)
    is_deleted = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class PriceHistory(Base):
    __tablename__ = "price_history"
    id = Column(Integer, primary_key=True, autoincrement=True)
    pet_id = Column(Integer, nullable=False)
    old_price = Column(Integer, nullable=False, default=0)
    new_price = Column(Integer, nullable=False, default=0)
    changed_by = Column(String(50), default="")
    created_at = Column(DateTime, default=func.now())


class IpBlock(Base):
    __tablename__ = "ip_blocks"
    id = Column(Integer, primary_key=True, autoincrement=True)
    ip_address = Column(String(50), nullable=False, unique=True)
    reason = Column(String(255), default="")
    created_by = Column(String(50), default="")
    created_at = Column(DateTime, default=func.now())
