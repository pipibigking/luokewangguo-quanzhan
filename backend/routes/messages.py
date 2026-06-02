import json
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Query, Request
from database import SessionLocal
from models import Message, MessageReply
from schemas import MessageCreate, ReplyCreate
from utils import message_to_dict, reply_to_dict, add_audit_log

router = APIRouter(prefix="/api", tags=["messages"])


@router.get("/messages")
def get_messages(include_read: bool = Query(True)):
    db = SessionLocal()
    query = db.query(Message).order_by(Message.created_at.desc())
    if not include_read:
        query = query.filter(Message.is_read == False)
    messages = query.all()
    result = []
    for m in messages:
        reply_count = db.query(MessageReply).filter(MessageReply.message_id == m.id).count()
        result.append(message_to_dict(m, reply_count))
    db.close()
    return result


@router.get("/messages/unread-count")
def get_unread_count():
    db = SessionLocal()
    count = db.query(Message).filter(Message.is_read == False).count()
    db.close()
    return {"count": count}


@router.post("/messages")
def create_message(body: MessageCreate, request: Request):
    if not body.nickname.strip() or not body.content.strip():
        raise HTTPException(status_code=400, detail="昵称和内容不能为空")

    db = SessionLocal()
    client_ip = request.client.host if request.client else "unknown"

    one_minute_ago = datetime.utcnow() - timedelta(minutes=1)
    recent = db.query(Message).filter(
        Message.ip_address == client_ip,
        Message.created_at >= one_minute_ago,
    ).first()
    if recent:
        db.close()
        raise HTTPException(status_code=429, detail="留言过于频繁，请1分钟后再试")

    message = Message(
        nickname=body.nickname.strip(),
        content=body.content.strip(),
        avatar_index=body.avatar_index,
        ip_address=client_ip,
        is_read=False,
    )
    db.add(message)
    db.commit()
    db.refresh(message)
    result = message_to_dict(message)
    db.close()
    return result


@router.put("/messages/{message_id}/read")
def mark_message_read(message_id: int):
    db = SessionLocal()
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        db.close()
        raise HTTPException(status_code=404, detail="留言不存在")
    message.is_read = True
    db.commit()
    db.close()
    return {"message": "已标记为已读"}


@router.put("/messages/read-all")
def mark_all_read():
    db = SessionLocal()
    db.query(Message).filter(Message.is_read == False).update({"is_read": True})
    db.commit()
    db.close()
    return {"message": "全部标记为已读"}


@router.delete("/messages/{message_id}")
def delete_message(message_id: int, request: Request):
    db = SessionLocal()
    message = db.query(Message).filter(Message.id == message_id).first()
    if not message:
        db.close()
        raise HTTPException(status_code=404, detail="留言不存在")
    admin_user = request.headers.get("x-admin-user", "")
    add_audit_log(db, admin_user, "delete_message", "message", message_id,
                  f"删除留言：{message.content[:20] if message.content else ''}")
    db.delete(message)
    db.commit()
    db.close()
    return {"message": "删除成功"}


@router.get("/messages/{message_id}/replies")
def get_message_replies(message_id: int):
    db = SessionLocal()
    replies = db.query(MessageReply).filter(
        MessageReply.message_id == message_id
    ).order_by(MessageReply.created_at.asc()).all()
    result = [reply_to_dict(r) for r in replies]
    db.close()
    return result


@router.post("/messages/{message_id}/replies")
def create_message_reply(message_id: int, body: ReplyCreate, request: Request):
    if not body.content.strip():
        raise HTTPException(status_code=400, detail="回复内容不能为空")

    db = SessionLocal()
    admin_user = request.headers.get("x-admin-user", "")
    is_admin = bool(admin_user)

    if not is_admin:
        message = db.query(Message).filter(Message.id == message_id).first()
        if not message:
            db.close()
            raise HTTPException(status_code=404, detail="留言不存在")
        if body.nickname.strip() != message.nickname:
            db.close()
            raise HTTPException(status_code=403, detail="只有该留言的发送者可以回复")

    reply = MessageReply(
        message_id=message_id,
        parent_reply_id=body.parent_reply_id or 0,
        content=body.content.strip(),
        admin_user=admin_user,
        nickname=body.nickname.strip() if body.nickname else "",
        avatar_url=body.avatar_url.strip() if body.avatar_url else "",
    )
    db.add(reply)
    db.commit()
    db.refresh(reply)
    result = reply_to_dict(reply)
    db.close()
    return result


@router.delete("/messages/replies/{reply_id}")
def delete_message_reply(reply_id: int):
    db = SessionLocal()
    reply = db.query(MessageReply).filter(MessageReply.id == reply_id).first()
    if not reply:
        db.close()
        raise HTTPException(status_code=404, detail="回复不存在")
    db.delete(reply)
    db.commit()
    db.close()
    return {"message": "删除成功"}
