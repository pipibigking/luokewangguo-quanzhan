import json
from database import SessionLocal
from models import AuditLog, PriceHistory


def add_audit_log(db, admin_user, action, target_type="", target_id=0, detail="", ip_address=""):
    db.add(AuditLog(
        admin_user=admin_user,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
        ip_address=ip_address,
    ))


def add_price_history(db, pet_id, old_price, new_price, changed_by=""):
    db.add(PriceHistory(
        pet_id=pet_id,
        old_price=old_price,
        new_price=new_price,
        changed_by=changed_by,
    ))


def pet_to_dict(pet) -> dict:
    return {
        "id": pet.id,
        "name": pet.name,
        "group": pet.group,
        "image_url": pet.image_url,
        "price": pet.price,
        "attributes": _safe_json(pet.attributes, []),
        "description": pet.description or "",
        "abilities": _safe_json(pet.abilities, []),
        "stage": pet.stage or "I阶段",
        "season": pet.season or "",
        "dex_number": pet.dex_number or "",
        "source_url": pet.source_url or "",
        "portrait_url": pet.portrait_url or "",
        "stats": _safe_json(pet.stats, {}),
        "height_weight": pet.height_weight or "",
        "star_value": pet.star_value or 0,
        "review_price": pet.review_price or 0,
        "egg_group": pet.egg_group or "",
        "category": pet.category or "普通精灵",
        "trait_name": pet.trait_name or "",
        "trait_desc": pet.trait_desc or "",
        "egg_image": pet.egg_image or "",
        "trait_icon": pet.trait_icon or "",
        "is_active": pet.is_active,
        "sort_order": pet.sort_order,
        "created_at": str(pet.created_at) if pet.created_at else None,
    }


def message_to_dict(m, reply_count=0) -> dict:
    return {
        "id": m.id,
        "nickname": m.nickname,
        "content": m.content,
        "avatar_index": m.avatar_index if m.avatar_index is not None else 0,
        "is_read": m.is_read,
        "has_reply": reply_count > 0,
        "reply_count": reply_count,
        "created_at": str(m.created_at) if m.created_at else "",
    }


def reply_to_dict(r) -> dict:
    return {
        "id": r.id,
        "message_id": r.message_id,
        "parent_reply_id": r.parent_reply_id or 0,
        "content": r.content,
        "admin_user": r.admin_user,
        "nickname": r.nickname,
        "avatar_url": r.avatar_url,
        "created_at": str(r.created_at) if r.created_at else "",
    }


def _safe_json(raw, default=None):
    if default is None:
        default = []
    try:
        return json.loads(raw)
    except Exception:
        return default
