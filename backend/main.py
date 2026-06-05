import os
import sys
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

current_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(current_dir)

# 确保项目根目录和 backend 目录都在 sys.path 中
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

app = FastAPI(title="洛克王国精灵展示 API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

from middleware import auth_middleware
app.middleware("http")(auth_middleware)

images_dir = os.path.join(project_dir, "images")
icons_dir = os.path.join(project_dir, "wiki_style_icons")

if os.path.exists(images_dir):
    app.mount("/images", StaticFiles(directory=images_dir), name="images")
    print(f"图片目录已挂载: {images_dir}")
else:
    print(f"警告: 图片目录不存在: {images_dir}")

uploads_dir = os.path.join(project_dir, "images", "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/images/uploads", StaticFiles(directory=uploads_dir), name="images_uploads")

if os.path.exists(icons_dir):
    app.mount("/icons", StaticFiles(directory=icons_dir), name="icons")
    print(f"属性图标目录已挂载: {icons_dir}")
else:
    print(f"警告: 属性图标目录不存在: {icons_dir}")

# ======== API 路由（放在前面，优先匹配） ========
from routes import routers
for router in routers:
    app.include_router(router)

# ======== 前端静态文件（放在最后，作为 fallback） ========
frontend_dist = os.path.join(project_dir, "frontend", "dist")
assets_dir = os.path.join(frontend_dist, "assets")

if os.path.exists(assets_dir):
    app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")
    print(f"[Deploy] 前端资源目录已加载: {assets_dir}")

if os.path.exists(frontend_dist):
    app.mount("/", StaticFiles(directory=frontend_dist, html=True), name="frontend")
    print(f"[Deploy] 前端静态文件已加载: {frontend_dist}")
    print("[Deploy] 访问 http://localhost:8004/ 打开前端页面")
else:
    print(f"[Deploy] 警告: 前端构建目录不存在: {frontend_dist}")
    print("[Deploy] 请先在 frontend 目录执行: npm run build")


def init_default_data():
    from database import SessionLocal
    from models import AdminAccount
    db = SessionLocal()
    if db.query(AdminAccount).count() == 0:
        db.add(AdminAccount(username="admin", password="admin123"))
        db.commit()
        print("已创建默认管理员账号: admin / admin123")
    db.close()


if __name__ == "__main__":
    import uvicorn
    from database_setup import run_migration
    run_migration()
    init_default_data()
    print("\n" + "=" * 50)
    print("  洛克王国异色精灵展示系统")
    print("  API 文档: http://localhost:8004/docs")
    print("  前端页面: http://localhost:8004/")
    print("=" * 50 + "\n")
    uvicorn.run(app, host="0.0.0.0", port=8004)
