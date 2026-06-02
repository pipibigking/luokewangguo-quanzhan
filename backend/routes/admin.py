from fastapi import APIRouter, HTTPException, Request
from database import SessionLocal
from models import AdminAccount
from schemas import AdminAccountCreate, AdminAccountUpdate, LoginRequest
from jwt import create_access_token, verify_access_token

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/login")
def admin_login(body: LoginRequest):
    db = SessionLocal()
    account = db.query(AdminAccount).filter(
        AdminAccount.username == body.username,
        AdminAccount.password == body.password,
    ).first()
    db.close()
    if account:
        token = create_access_token({"sub": account.username})
        return {"success": True, "token": token, "username": account.username, "message": "登录成功"}
    raise HTTPException(status_code=401, detail="账号或密码错误")


@router.get("/verify")
def verify_token(request: Request):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未提供有效的认证凭证")
    token = auth_header.split(" ", 1)[1]
    payload = verify_access_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Token 无效或已过期")
    return {"valid": True, "username": payload.get("sub")}


@router.get("/accounts")
def get_admin_accounts():
    db = SessionLocal()
    accounts = db.query(AdminAccount).all()
    result = [
        {
            "id": acc.id,
            "username": acc.username,
            "password": acc.password,
            "created_at": str(acc.created_at) if acc.created_at else "",
            "updated_at": str(acc.updated_at) if acc.updated_at else "",
        }
        for acc in accounts
    ]
    db.close()
    return result


@router.post("/accounts")
def create_admin_account(body: AdminAccountCreate):
    db = SessionLocal()
    existing = db.query(AdminAccount).filter(AdminAccount.username == body.username).first()
    if existing:
        db.close()
        raise HTTPException(status_code=400, detail="账号已存在")
    account = AdminAccount(username=body.username, password=body.password)
    db.add(account)
    db.commit()
    db.refresh(account)
    result = {
        "id": account.id,
        "username": account.username,
        "created_at": str(account.created_at) if account.created_at else "",
        "updated_at": str(account.updated_at) if account.updated_at else "",
    }
    db.close()
    return result


@router.put("/accounts/{username}")
def update_admin_account(username: str, body: AdminAccountUpdate):
    db = SessionLocal()
    account = db.query(AdminAccount).filter(AdminAccount.username == username).first()
    if not account:
        db.close()
        raise HTTPException(status_code=404, detail="账号不存在")
    account.password = body.password
    db.commit()
    db.refresh(account)
    result = {
        "id": account.id,
        "username": account.username,
        "updated_at": str(account.updated_at) if account.updated_at else "",
    }
    db.close()
    return result


@router.delete("/accounts/{username}")
def delete_admin_account(username: str):
    db = SessionLocal()
    account = db.query(AdminAccount).filter(AdminAccount.username == username).first()
    if not account:
        db.close()
        raise HTTPException(status_code=404, detail="账号不存在")
    count = db.query(AdminAccount).count()
    if count <= 1:
        db.close()
        raise HTTPException(status_code=400, detail="至少保留一个管理员账号")
    db.delete(account)
    db.commit()
    db.close()
    return {"message": "删除成功"}
