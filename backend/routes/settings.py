import os
import uuid
import shutil
from fastapi import APIRouter, HTTPException, UploadFile, File, Body, Query
from database import SessionLocal
from models import Announcement, GroupColor, Pet, SiteConfig, AuditLog, PriceHistory, IpBlock, MessageAvatar
from schemas import AnnouncementBody, GroupColorUpdate, GroupRename

router = APIRouter(prefix="/api", tags=["settings"])

# 背景图片存储目录
current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
project_dir = os.path.dirname(current_dir)
BG_DIR = os.path.join(project_dir, "images", "bg")
os.makedirs(BG_DIR, exist_ok=True)

BUILTIN_AVATARS = [
    {"id": -1, "name": "迪莫", "url": "/images/avatar/迪莫.jpg"},
    {"id": -2, "name": "火花", "url": "/images/avatar/火花.jpg"},
    {"id": -3, "name": "菊花梨", "url": "/images/avatar/菊花梨.jpg"},
    {"id": -4, "name": "喵喵", "url": "/images/avatar/喵喵.jpg"},
    {"id": -5, "name": "水蓝蓝", "url": "/images/avatar/水蓝蓝.jpg"},
    {"id": -6, "name": "鸭吉吉", "url": "/images/avatar/鸭吉吉.jpg"},
]


@router.get("/groups")
def get_groups():
    db = SessionLocal()
    groups = db.query(Pet.group).distinct().all()
    result = [g[0] for g in groups]
    db.close()
    return result


@router.put("/groups/{group_name}")
def rename_group(group_name: str, body: GroupRename):
    db = SessionLocal()
    new_name = body.new_name.strip()
    if not new_name:
        db.close()
        raise HTTPException(status_code=400, detail="新名称不能为空")
    updated = db.query(Pet).filter(Pet.group == group_name).update({"group": new_name})
    color_record = db.query(GroupColor).filter(GroupColor.group_name == group_name).first()
    if color_record:
        target = db.query(GroupColor).filter(GroupColor.group_name == new_name).first()
        if target:
            target.color = color_record.color
            db.delete(color_record)
        else:
            color_record.group_name = new_name
    db.commit()
    db.close()
    return {"message": f"已将 {updated} 只精灵从 '{group_name}' 移至 '{new_name}'", "old_name": group_name, "new_name": new_name}


@router.delete("/groups/{group_name}")
def delete_group(group_name: str, move_to: str = Query("草稿")):
    """删除分组：组内精灵会整体转移到 move_to 指定的分组（默认草稿）。"""
    db = SessionLocal()
    move_to = (move_to or "草稿").strip()
    if move_to == group_name:
        db.close()
        raise HTTPException(status_code=400, detail="转移目标不能是当前分组")
    moved = db.query(Pet).filter(Pet.group == group_name).update({"group": move_to})
    color_record = db.query(GroupColor).filter(GroupColor.group_name == group_name).first()
    if color_record:
        db.delete(color_record)
    db.commit()
    db.close()
    return {
        "message": f"已删除分组 '{group_name}'，{moved} 只精灵转移至 '{move_to}'",
        "group_name": group_name,
        "move_to": move_to,
        "moved": moved,
    }


@router.get("/group-colors")
def get_group_colors():
    db = SessionLocal()
    colors = db.query(GroupColor).all()
    result = {c.group_name: c.color for c in colors}
    db.close()
    return result


@router.put("/group-colors/{group_name}")
def update_group_color(group_name: str, body: GroupColorUpdate):
    db = SessionLocal()
    record = db.query(GroupColor).filter(GroupColor.group_name == group_name).first()
    if record:
        record.color = body.color
    else:
        record = GroupColor(group_name=group_name, color=body.color)
        db.add(record)
    db.commit()
    db.refresh(record)
    result = {
        "group_name": record.group_name,
        "color": record.color,
        "updated_at": str(record.updated_at) if record.updated_at else "",
    }
    db.close()
    return result


@router.get("/announcement")
def get_announcement():
    db = SessionLocal()
    announcement = db.query(Announcement).first()
    db.close()
    if not announcement:
        return {"id": 0, "content": "", "updated_at": ""}
    return {
        "id": announcement.id,
        "content": announcement.content,
        "updated_at": str(announcement.updated_at) if announcement.updated_at else "",
    }


@router.put("/announcement")
def update_announcement(body: AnnouncementBody):
    db = SessionLocal()
    announcement = db.query(Announcement).first()
    if announcement:
        announcement.content = body.content
    else:
        announcement = Announcement(content=body.content)
        db.add(announcement)
    db.commit()
    db.refresh(announcement)
    result = {
        "id": announcement.id,
        "content": announcement.content,
        "updated_at": str(announcement.updated_at) if announcement.updated_at else "",
    }
    db.close()
    return result


@router.get("/site-config")
def get_site_config():
    db = SessionLocal()
    try:
        configs = db.query(SiteConfig).all()
        return {c.key: c.value for c in configs}
    finally:
        db.close()


@router.put("/site-config")
def update_site_config(body: dict = Body(...)):
    db = SessionLocal()
    try:
        for key, value in body.items():
            existing = db.query(SiteConfig).filter(SiteConfig.key == key).first()
            if existing:
                existing.value = value
            else:
                db.add(SiteConfig(key=key, value=value))
        db.commit()
        return {"message": "保存成功"}
    finally:
        db.close()


@router.post("/interface-bg/replace-header")
async def replace_header_bg(file: UploadFile = File(...)):
    """替换 Header 区域背景图：读取上传文件原名保存到 images/bg，更新 site_config，不生成备份"""
    original_name = os.path.basename(file.filename or "header_bg.jpg")
    file_path = os.path.join(BG_DIR, original_name)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    url = f"/images/bg/{original_name}"

    db = SessionLocal()
    try:
        existing = db.query(SiteConfig).filter(SiteConfig.key == "bg_home").first()
        if existing:
            existing.value = url
        else:
            db.add(SiteConfig(key="bg_home", value=url))
        db.commit()
    finally:
        db.close()

    return {"message": "Header 背景已替换", "url": url}


@router.post("/interface-bg/replace-announcement")
async def replace_announcement_bg(file: UploadFile = File(...)):
    """替换公告栏背景图：读取上传文件原名保存到 images/bg，更新 site_config，不生成备份"""
    original_name = os.path.basename(file.filename or "announcement_bg.jpg")
    file_path = os.path.join(BG_DIR, original_name)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    url = f"/images/bg/{original_name}"

    db = SessionLocal()
    try:
        existing = db.query(SiteConfig).filter(SiteConfig.key == "bg_announcement_bar").first()
        if existing:
            existing.value = url
        else:
            db.add(SiteConfig(key="bg_announcement_bar", value=url))
        db.commit()
    finally:
        db.close()

    return {"message": "公告栏背景已替换", "url": url}


@router.get("/audit-logs")
def get_audit_logs(limit: int = Query(50), offset: int = Query(0)):
    db = SessionLocal()
    try:
        logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).offset(offset).limit(limit).all()
        return [
            {
                "id": l.id, "admin_user": l.admin_user, "action": l.action,
                "target_type": l.target_type, "target_id": l.target_id,
                "detail": l.detail, "ip_address": l.ip_address,
                "created_at": str(l.created_at) if l.created_at else "",
            }
            for l in logs
        ]
    finally:
        db.close()


@router.get("/price-history/{pet_id}")
def get_price_history(pet_id: int):
    db = SessionLocal()
    try:
        records = db.query(PriceHistory).filter(
            PriceHistory.pet_id == pet_id
        ).order_by(PriceHistory.created_at.desc()).limit(20).all()
        return [
            {
                "id": r.id, "old_price": r.old_price, "new_price": r.new_price,
                "changed_by": r.changed_by,
                "created_at": str(r.created_at) if r.created_at else "",
            }
            for r in records
        ]
    finally:
        db.close()


@router.get("/ip-blocks")
def get_ip_blocks():
    db = SessionLocal()
    try:
        blocks = db.query(IpBlock).all()
        return [
            {"id": b.id, "ip_address": b.ip_address, "reason": b.reason,
             "created_by": b.created_by, "created_at": str(b.created_at) if b.created_at else ""}
            for b in blocks
        ]
    finally:
        db.close()


@router.post("/ip-blocks")
def create_ip_block(body: dict = Body(...)):
    ip = body.get("ip_address", "").strip()
    reason = body.get("reason", "")
    if not ip:
        raise HTTPException(status_code=400, detail="IP地址不能为空")
    db = SessionLocal()
    try:
        existing = db.query(IpBlock).filter(IpBlock.ip_address == ip).first()
        if existing:
            raise HTTPException(status_code=409, detail="该IP已在黑名单中")
        block = IpBlock(ip_address=ip, reason=reason, created_by=body.get("created_by", ""))
        db.add(block)
        db.commit()
        return {"message": "添加成功"}
    finally:
        db.close()


@router.delete("/ip-blocks/{block_id}")
def delete_ip_block(block_id: int):
    db = SessionLocal()
    try:
        block = db.query(IpBlock).filter(IpBlock.id == block_id).first()
        if not block:
            raise HTTPException(status_code=404, detail="记录不存在")
        db.delete(block)
        db.commit()
        return {"message": "删除成功"}
    finally:
        db.close()


@router.get("/message-avatars")
def get_message_avatars():
    db = SessionLocal()
    try:
        custom = db.query(MessageAvatar).order_by(MessageAvatar.id).all()
        custom_list = [{"id": a.id, "name": a.name, "url": a.url} for a in custom]
    finally:
        db.close()
    return {"builtin": BUILTIN_AVATARS, "custom": custom_list}


@router.post("/message-avatars/upload")
async def upload_message_avatar(file: UploadFile = File(...), name: str = ""):
    ext = os.path.splitext(file.filename or "avatar.png")[1] or ".png"
    raw_name = os.path.splitext(os.path.basename(file.filename or "自定义"))[0]
    avatar_name = name if name else raw_name
    filename = f"avatar_{uuid.uuid4().hex[:8]}{ext}"
    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    project_dir = os.path.dirname(current_dir)
    uploads_dir = os.path.join(project_dir, "images", "uploads")
    os.makedirs(uploads_dir, exist_ok=True)
    file_path = os.path.join(uploads_dir, filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)
    url = f"/images/uploads/{filename}"
    db = SessionLocal()
    try:
        avatar = MessageAvatar(url=url, name=avatar_name)
        db.add(avatar)
        db.commit()
        db.refresh(avatar)
        return {"id": avatar.id, "name": avatar.name, "url": avatar.url}
    finally:
        db.close()


@router.delete("/message-avatars/{avatar_id}")
def delete_message_avatar(avatar_id: int):
    db = SessionLocal()
    try:
        avatar = db.query(MessageAvatar).filter(MessageAvatar.id == avatar_id).first()
        if not avatar:
            raise HTTPException(status_code=404, detail="头像不存在")
        db.delete(avatar)
        db.commit()
        return {"message": "删除成功"}
    finally:
        db.close()
