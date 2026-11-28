import json
from fastapi import APIRouter, HTTPException, Query, Request
from sqlalchemy import func
from database import SessionLocal
from models import Pet
from schemas import PetCreate, PetUpdate
from utils import add_audit_log, add_price_history, pet_to_dict

router = APIRouter(prefix="/api", tags=["pets"])


@router.get("/pets")
def get_pets(
    group: str = Query(None),
    search: str = Query(None),
    sort_by: str = Query("price"),
    sort_order: str = Query("asc"),
    attribute: str = Query(None),
    include_inactive: bool = Query(False),
):
    db = SessionLocal()
    query = db.query(Pet)
    if not include_inactive:
        query = query.filter(Pet.is_active == True)
    pets = query.all()

    result = [pet_to_dict(p) for p in pets]

    if group:
        result = [p for p in result if p["group"] == group]
    if search:
        result = [p for p in result if search.lower() in p["name"].lower()]
    if attribute:
        result = [p for p in result if attribute in p["attributes"]]

    valid_sort_fields = ["id", "price", "name", "sort_order"]
    if sort_by not in valid_sort_fields:
        sort_by = "price"
    reverse = sort_order == "desc"
    result.sort(key=lambda x: x[sort_by], reverse=reverse)
    result.sort(key=lambda x: x.get("sort_order", 0))

    db.close()
    return result


@router.get("/pets/{pet_id}")
def get_pet(pet_id: int):
    db = SessionLocal()
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="精灵不存在")
    result = pet_to_dict(pet)
    db.close()
    return result


@router.post("/pets")
def create_pet(body: PetCreate, request: Request):
    db = SessionLocal()
    max_order = db.query(func.max(Pet.sort_order)).scalar() or 0
    pet = Pet(
        name=body.name,
        group=body.group,
        image_url=body.image_url,
        price=body.price,
        attributes=json.dumps(body.attributes, ensure_ascii=False),
        description=body.description,
        abilities=json.dumps(body.abilities, ensure_ascii=False) if body.abilities else "[]",
        stage=body.stage,
        season=body.season,
        dex_number=body.dex_number,
        source_url=body.source_url,
        portrait_url=body.portrait_url,
        stats=json.dumps(body.stats or {}, ensure_ascii=False),
        height_weight=body.height_weight,
        star_value=body.star_value,
        review_price=body.review_price,
        egg_group=body.egg_group,
        category=body.category,
        trait_name=body.trait_name,
        trait_desc=body.trait_desc,
        egg_image=body.egg_image,
        trait_icon=body.trait_icon,
        is_active=body.is_active,
        sort_order=max_order + 1,
    )
    db.add(pet)
    db.commit()
    db.refresh(pet)
    admin_user = request.headers.get("x-admin-user", "")
    add_audit_log(db, admin_user, "create_pet", "pet", pet.id, f"创建精灵：{pet.name}")
    db.commit()
    result = pet_to_dict(pet)
    db.close()
    return result


@router.put("/pets/sort-order")
async def batch_update_sort_order(request: Request):
    data = await request.json()
    items = data.get("items", [])
    db = SessionLocal()
    count = 0
    for item in items:
        try:
            pet_id = int(item.get("id", 0))
            sort_val = int(item.get("sort_order", 0))
            pet = db.query(Pet).filter(Pet.id == pet_id).first()
            if pet:
                pet.sort_order = sort_val
                count += 1
        except (ValueError, TypeError):
            continue
    db.commit()
    db.close()
    return {"message": f"已更新 {count} 只精灵的排序", "count": count}


@router.put("/pets/{pet_id}")
def update_pet(pet_id: int, body: PetUpdate, request: Request):
    db = SessionLocal()
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        db.close()
        raise HTTPException(status_code=404, detail="精灵不存在")

    old_price = pet.price
    update_data = body.dict(exclude_unset=True)
    if "attributes" in update_data:
        update_data["attributes"] = json.dumps(update_data["attributes"], ensure_ascii=False)
    if "abilities" in update_data:
        update_data["abilities"] = json.dumps(update_data["abilities"], ensure_ascii=False)
    if "stats" in update_data:
        update_data["stats"] = json.dumps(update_data["stats"] or {}, ensure_ascii=False)
    if "stage" in update_data and not update_data["stage"]:
        update_data["stage"] = "I阶段"

    for key, value in update_data.items():
        setattr(pet, key, value)

    admin_user = request.headers.get("x-admin-user", "")
    if "price" in update_data and update_data["price"] != old_price:
        add_price_history(db, pet_id, old_price, update_data["price"])
        add_audit_log(db, admin_user, "update_price", "pet", pet_id,
                      f"价格 {old_price} → {update_data['price']}")

    db.commit()
    db.refresh(pet)
    result = pet_to_dict(pet)
    db.close()
    return result


@router.delete("/pets/{pet_id}")
def delete_pet(pet_id: int, request: Request):
    db = SessionLocal()
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        db.close()
        raise HTTPException(status_code=404, detail="精灵不存在")
    pet_name = pet.name
    db.delete(pet)
    admin_user = request.headers.get("x-admin-user", "")
    add_audit_log(db, admin_user, "delete_pet", "pet", pet_id, f"删除精灵：{pet_name}")
    db.commit()
    db.close()
    return {"message": "删除成功"}


@router.patch("/pets/{pet_id}/toggle-active")
def toggle_active(pet_id: int, request: Request):
    db = SessionLocal()
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    if not pet:
        db.close()
        raise HTTPException(status_code=404, detail="精灵不存在")
    pet.is_active = not pet.is_active
    status_text = "上架" if pet.is_active else "下架"
    admin_user = request.headers.get("x-admin-user", "")
    add_audit_log(db, admin_user, "toggle_active", "pet", pet_id, f"{pet.name} → {status_text}")
    db.commit()
    db.refresh(pet)
    result = pet_to_dict(pet)
    db.close()
    return result


@router.patch("/pets/batch-activate")
def batch_activate():
    db = SessionLocal()
    count = db.query(Pet).filter(Pet.is_active == False, Pet.group != "草稿").update({"is_active": True})
    db.commit()
    db.close()
    return {"message": f"已上架 {count} 只精灵", "count": count}


@router.patch("/pets/batch-deactivate")
def batch_deactivate():
    db = SessionLocal()
    count = db.query(Pet).filter(Pet.is_active == True, Pet.group != "草稿").update({"is_active": False})
    db.commit()
    db.close()
    return {"message": f"已下架 {count} 只精灵", "count": count}
