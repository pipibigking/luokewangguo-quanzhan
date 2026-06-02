from fastapi import Request
from fastapi.responses import JSONResponse
from jwt import verify_access_token


async def auth_middleware(request: Request, call_next):
    path = request.url.path
    method = request.method

    public_paths = ("/api/admin/login", "/api/admin/verify")
    if path in public_paths:
        return await call_next(request)

    if path.startswith("/api/admin/"):
        return await _enforce_auth(request, call_next)

    if method == "POST" and path == "/api/messages":
        return await call_next(request)

    if method in ("POST", "PUT", "PATCH", "DELETE"):
        return await _enforce_auth(request, call_next)

    return await call_next(request)


async def _enforce_auth(request: Request, call_next):
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return JSONResponse(status_code=401, content={"detail": "未提供有效的认证凭证"})
    token = auth_header.split(" ", 1)[1]
    payload = verify_access_token(token)
    if payload is None:
        return JSONResponse(status_code=401, content={"detail": "Token 无效或已过期"})
    request.state.admin_user = payload.get("sub")
    return await call_next(request)
