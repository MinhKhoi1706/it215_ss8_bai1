from enum import Enum
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import date

app = FastAPI()

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class Shift(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierBase(BaseModel):
    code: str
    name: str
    max_weight_capacity: int
    status: CarrierStatus

class CarrierCreate(CarrierBase):
    pass

class CarrierUpdate(BaseModel):
    code: Optional[str]
    name: Optional[str]
    max_weight_capacity: Optional[int]
    status: Optional[CarrierStatus]

class Carrier(CarrierBase):
    id: int

class ShipmentBase(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int
    dispatch_date: date
    shift: Shift

class ShipmentCreate(ShipmentBase):
    pass

class Shipment(ShipmentBase):
    id: int

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]
shipments = [
    {"id": 1, "carrier_id": 1, "order_reference": "ORD-2026-001", "total_weight": 4200, "dispatch_date": "2026-07-01", "shift": "MORNING"}
]

def get_carrier_by_id(carrier_id: int):
    for carrier in carriers:
        if carrier["id"] == carrier_id:
            return carrier
    return None

@app.post("/carriers", response_model=Carrier, status_code=201)
def create_carrier(payload: CarrierCreate):
    if not payload.code or not payload.code.strip():
        raise HTTPException(status_code=400, detail="Mã vận chuyển không được để trống")
    if not payload.name or len(payload.name.strip()) < 3:
        raise HTTPException(status_code=400, detail="Tên không được để trống và phải có ít nhất 3 ký tự")
    if payload.max_weight_capacity <= 0:
        raise HTTPException(status_code=400, detail="Tải trọng tối đa phải lớn hơn 0")
    normalized_code = payload.code.strip().upper()
    for carrier in carriers:
        if carrier["code"].upper() == normalized_code:
            raise HTTPException(status_code=400, detail="Mã vận chuyển phải là duy nhất")
    new_id = max((carrier["id"] for carrier in carriers), default=0) + 1
    carrier = {
        "id": new_id,
        "code": normalized_code,
        "name": payload.name.strip(),
        "max_weight_capacity": payload.max_weight_capacity,
        "status": payload.status.value
    }
    carriers.append(carrier)
    return carrier

@app.get("/carriers", response_model=List[Carrier])
def list_carriers(
    keyword: Optional[str] = Query(None),
    status: Optional[CarrierStatus] = Query(None),
    min_weight: Optional[int] = Query(None, gt=0)
):
    results = carriers
    if keyword is not None:
        value = keyword.strip().lower()
        results = [c for c in results if value in c["code"].lower() or value in c["name"].lower()]
    if status is not None:
        results = [c for c in results if c["status"] == status.value]
    if min_weight is not None:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]
    return results

@app.get("/carriers/{carrier_id}", response_model=Carrier)
def get_carrier(carrier_id: int):
    carrier = get_carrier_by_id(carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    return carrier

@app.put("/carriers/{carrier_id}", response_model=Carrier)
def update_carrier(carrier_id: int, payload: CarrierUpdate):
    carrier = get_carrier_by_id(carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    if payload.code is not None:
        if not payload.code.strip():
            raise HTTPException(status_code=400, detail="Mã vận chuyển không được để trống")
        normalized_code = payload.code.strip().upper()
        for item in carriers:
            if item["id"] != carrier_id and item["code"].upper() == normalized_code:
                raise HTTPException(status_code=400, detail="Mã vận chuyển phải là duy nhất")
        carrier["code"] = normalized_code
    if payload.name is not None:
        if len(payload.name.strip()) < 3:
            raise HTTPException(status_code=400, detail="Tên không được để trống và phải có ít nhất 3 ký tự")
        carrier["name"] = payload.name.strip()
    if payload.max_weight_capacity is not None:
        if payload.max_weight_capacity <= 0:
            raise HTTPException(status_code=400, detail="Tải trọng tối đa phải lớn hơn 0")
        carrier["max_weight_capacity"] = payload.max_weight_capacity
    if payload.status is not None:
        carrier["status"] = payload.status.value
    return carrier

@app.delete("/carriers/{carrier_id}", status_code=204)
def delete_carrier(carrier_id: int):
    carrier = get_carrier_by_id(carrier_id)
    if carrier is None:
        raise HTTPException(status_code=404, detail="Carrier not found")
    carriers.remove(carrier)

@app.post("/shipments", response_model=Shipment, status_code=201)
def create_shipment(payload: ShipmentCreate):
    carrier = get_carrier_by_id(payload.carrier_id)
    if carrier is None:
        raise HTTPException(status_code=400, detail="Không tìm thấy đối tác vận chuyển")
    if carrier["status"] != CarrierStatus.ACTIVE.value:
        raise HTTPException(status_code=400, detail="Đối tác vận chuyển phải đang hoạt động")
    if payload.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Tổng khối lượng không được vượt quá năng lực vận chuyển")
    for shipment in shipments:
        if shipment["carrier_id"] == payload.carrier_id and shipment["dispatch_date"] == payload.dispatch_date.isoformat() and shipment["shift"] == payload.shift.value:
            raise HTTPException(status_code=400, detail="Đối tác đã có chuyến giao hàng cùng ngày và cùng ca")
    new_id = max((shipment["id"] for shipment in shipments), default=0) + 1
    shipment = {
        "id": new_id,
        "carrier_id": payload.carrier_id,
        "order_reference": payload.order_reference.strip(),
        "total_weight": payload.total_weight,
        "dispatch_date": payload.dispatch_date.isoformat(),
        "shift": payload.shift.value
    }
    shipments.append(shipment)
    return shipment

@app.get("/shipments", response_model=List[Shipment])
def list_shipments():
    return shipments
