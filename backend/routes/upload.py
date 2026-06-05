import os
import uuid
import shutil
from fastapi import APIRouter, UploadFile, File, Request
from database import SessionLocal
from models import UploadedImage

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload")
async def upload_pet_image(file: UploadFile = File(...), request: Request = None):
    ext = os.path.splitext(file.filename or "image.png")[1] or ".png"
    filename = f"{uuid.uuid4().hex}{ext}"

    current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    project_dir = os.path.dirname(current_dir)
    uploads_dir = os.path.join(project_dir, "images", "uploads")
    os.makedirs(uploads_dir, exist_ok=True)

    file_path = os.path.join(uploads_dir, filename)
    with open(file_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    width, height = 0, 0
    try:
        from PIL import Image
        with Image.open(file_path) as img:
            width, height = img.size
    except Exception:
        pass

    file_size = os.path.getsize(file_path)
    url = f"/images/uploads/{filename}"

    db = SessionLocal()
    try:
        uploaded = UploadedImage(
            filename=filename,
            original_name=file.filename or "",
            url=url,
            file_size=file_size,
            file_type=file.content_type or "",
            width=width,
            height=height,
            uploaded_by=request.headers.get("x-admin-user", "") if request else "",
            related_type="pet",
            related_id=0,
        )
        db.add(uploaded)
        db.commit()
        db.refresh(uploaded)
        image_id = uploaded.id
    finally:
        db.close()

    return {
        "id": image_id,
        "url": url,
        "filename": filename,
        "file_size": file_size,
        "width": width,
        "height": height,
        "file_type": file.content_type or "",
    }
