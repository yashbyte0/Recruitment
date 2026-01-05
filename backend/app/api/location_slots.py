"""
Location Slot API Endpoints
Manages location slot availability and demand analysis
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.location_slot import LocationSlot
from app.models.enums import FieldTypeEnum
from app.schemas.location_slot import (
    LocationSlotCreate,
    LocationSlotUpdate,
    LocationSlotResponse,
    LocationSlotSummary,
    LocationDemandAnalysis
)
from app.services.location_slot_service import get_location_slot_service

router = APIRouter(prefix="/location-slots", tags=["Location Slots"])


@router.get("", response_model=List[LocationSlotResponse])
def get_location_slots(
    location_name: Optional[str] = None,
    field_type: Optional[FieldTypeEnum] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    Get location slots with optional filters.

    Filters:
    - location_name: Filter by specific location
    - field_type: Filter by field type (HIGH_ALTITUDE, ON_FIELD, PEACE)
    - is_active: Filter active/inactive slots
    """
    service = get_location_slot_service()

    if location_name and field_type:
        # Get specific slots
        slots = service.get_available_slots(db, location_name, field_type)
    else:
        # Get all slots
        slots = service.get_all_available_slots(db, is_active=is_active if is_active is not None else True)

        # Apply manual filters
        if location_name:
            slots = [s for s in slots if s.location_name == location_name]
        if field_type:
            slots = [s for s in slots if s.field_type == field_type]

    return slots


@router.get("/summary", response_model=List[LocationSlotSummary])
def get_location_slot_summary(
    location_name: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get summary of available slots grouped by location and field type.

    Returns total available slots for each location-field combination.
    """
    service = get_location_slot_service()
    return service.get_slot_summary(db, location_name)


@router.post("", response_model=LocationSlotResponse)
def create_location_slot(
    slot_data: LocationSlotCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new location slot entry.

    Use this to register new position openings at specific locations.
    """
    # Check if slot already exists
    existing = db.query(LocationSlot).filter(
        LocationSlot.location_name == slot_data.location_name,
        LocationSlot.field_type == slot_data.field_type,
        LocationSlot.is_active == True,
        LocationSlot.valid_from == slot_data.valid_from
    ).first()

    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Active slot already exists for {slot_data.location_name} on {slot_data.valid_from}"
        )

    new_slot = LocationSlot(**slot_data.model_dump())
    db.add(new_slot)
    db.commit()
    db.refresh(new_slot)

    return new_slot


@router.get("/{slot_id}", response_model=LocationSlotResponse)
def get_location_slot(
    slot_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific location slot by ID."""
    slot = db.query(LocationSlot).filter(LocationSlot.id == slot_id).first()

    if not slot:
        raise HTTPException(status_code=404, detail="Location slot not found")

    return slot


@router.put("/{slot_id}", response_model=LocationSlotResponse)
def update_location_slot(
    slot_id: str,
    slot_data: LocationSlotUpdate,
    db: Session = Depends(get_db)
):
    """Update a location slot."""
    slot = db.query(LocationSlot).filter(LocationSlot.id == slot_id).first()

    if not slot:
        raise HTTPException(status_code=404, detail="Location slot not found")

    # Update fields
    update_data = slot_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(slot, field, value)

    db.commit()
    db.refresh(slot)

    return slot


@router.delete("/{slot_id}")
def delete_location_slot(
    slot_id: str,
    db: Session = Depends(get_db)
):
    """Delete a location slot (sets is_active to False instead of hard delete)."""
    slot = db.query(LocationSlot).filter(LocationSlot.id == slot_id).first()

    if not slot:
        raise HTTPException(status_code=404, detail="Location slot not found")

    # Soft delete
    slot.is_active = False
    db.commit()

    return {"message": "Location slot deactivated successfully"}


@router.get("/demand/{location_name}", response_model=LocationDemandAnalysis)
def get_location_demand_analysis(
    location_name: str,
    years: int = 2,
    db: Session = Depends(get_db)
):
    """
    Get historical demand analysis for a location.

    Analyzes past posting patterns to provide insights:
    - Average posting duration
    - Total posting count
    - Rank distribution
    - Field type distribution
    - Demand trend (increasing/stable/decreasing)
    """
    service = get_location_slot_service()
    analysis = service.get_historical_demand(db, location_name, years)

    return LocationDemandAnalysis(**analysis)


@router.get("/predict/{location_name}/{field_type}")
def predict_demand(
    location_name: str,
    field_type: FieldTypeEnum,
    db: Session = Depends(get_db)
):
    """
    Predict future demand for a location and field type.

    Returns predicted demand for 3, 6, and 12 months ahead.
    """
    service = get_location_slot_service()
    prediction = service.predict_future_demand(db, location_name, field_type)

    return prediction
