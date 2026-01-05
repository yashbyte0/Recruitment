"""
Candidates API Endpoints
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.crud.candidate import candidate_crud
from app.schemas.candidate import (
    CandidateCreate, CandidateUpdate, CandidateResponse, CandidateListResponse
)
from app.models.enums import CandidateStatusEnum

router = APIRouter()


@router.get("", response_model=CandidateListResponse)
def list_candidates(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    status: Optional[CandidateStatusEnum] = None,
    db: Session = Depends(get_db)
):
    """List all candidates with pagination"""
    candidates, total = candidate_crud.get_multi(db, skip, limit, status)
    return CandidateListResponse(
        items=candidates,
        total=total,
        skip=skip,
        limit=limit
    )


@router.get("/{candidate_id}", response_model=CandidateResponse)
def get_candidate(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific candidate by ID"""
    candidate = candidate_crud.get(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate


@router.post("", response_model=CandidateResponse, status_code=201)
def create_candidate(
    candidate_data: CandidateCreate,
    db: Session = Depends(get_db)
):
    """Create a new candidate"""
    return candidate_crud.create(db, candidate_data)


@router.put("/{candidate_id}", response_model=CandidateResponse)
def update_candidate(
    candidate_id: str,
    candidate_data: CandidateUpdate,
    db: Session = Depends(get_db)
):
    """Update a candidate"""
    candidate = candidate_crud.get(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return candidate_crud.update(db, candidate, candidate_data)


@router.delete("/{candidate_id}", status_code=204)
def delete_candidate(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """Delete a candidate"""
    candidate = candidate_crud.get(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    candidate_crud.delete(db, candidate_id)
    return None


@router.post("/bulk-import", response_model=dict)
def bulk_import_candidates(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Import candidates from a file (CSV/Excel)"""
    import pandas as pd
    from io import BytesIO
    from datetime import datetime

    # Read file based on extension
    content = file.file.read()
    file_ext = file.filename.split('.')[-1].lower()

    if file_ext in ['csv']:
        df = pd.read_csv(BytesIO(content))
    elif file_ext in ['xlsx', 'xls']:
        df = pd.read_excel(BytesIO(content))
    else:
        raise HTTPException(status_code=400, detail="Unsupported file format")

    # Process and import candidates
    imported = 0
    errors = []

    for idx, row in df.iterrows():
        try:
            # Parse date_of_birth if provided
            dob_val = row.get('date_of_birth')
            if dob_val and pd.notna(dob_val):
                dob = pd.to_datetime(dob_val).date()
            else:
                dob = None

            # Parse experience_by_field if provided
            exp_field_str = row.get('experience_by_field', '')
            if exp_field_str and pd.notna(exp_field_str):
                try:
                    import json
                    experience_by_field = json.loads(exp_field_str)
                except:
                    experience_by_field = {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0}
            else:
                experience_by_field = {"HIGH_ALTITUDE": 0, "ON_FIELD": 0, "PEACE": 0}

            # Parse medical_fitness_status if provided
            medical_str = row.get('medical_fitness_status', '')
            if medical_str and pd.notna(medical_str):
                try:
                    medical_fitness_status = json.loads(medical_str)
                except:
                    medical_fitness_status = {"overall": "FIT"}
            else:
                medical_fitness_status = {"overall": "FIT"}

            # Parse preferred_fields
            preferred_str = row.get('preferred_fields', '')
            if preferred_str and pd.notna(preferred_str):
                preferred_fields = [f.strip().upper().replace(' ', '_') for f in str(preferred_str).split(',')]
            else:
                preferred_fields = []

            # Parse medical_contraindications
            contraindications_str = row.get('medical_contraindications', '')
            if contraindications_str and pd.notna(contraindications_str):
                medical_contraindications = [f.strip().upper().replace(' ', '_') for f in str(contraindications_str).split(',')]
            else:
                medical_contraindications = []

            candidate_data = CandidateCreate(
                name=str(row['name']),
                date_of_birth=dob,
                rank=str(row['rank']).upper().replace(' ', '_'),
                experience_years=int(row.get('experience_years', 0)),
                experience_by_field=experience_by_field,
                current_status=str(row.get('status', 'AVAILABLE')).upper().replace(' ', '_'),
                medical_fitness_status=medical_fitness_status,
                preferred_fields=preferred_fields,
                medical_contraindications=medical_contraindications
            )
            candidate_crud.create(db, candidate_data)
            imported += 1
        except Exception as e:
            errors.append(f"Row {idx + 1}: {str(e)}")

    return {
        "imported": imported,
        "total": len(df),
        "errors": errors
    }


@router.get("/search/available", response_model=list[CandidateResponse])
def search_available_candidates(
    field_type: Optional[str] = None,
    min_experience: Optional[int] = None,
    max_age: Optional[int] = None,
    db: Session = Depends(get_db)
):
    """Search for available candidates based on criteria"""
    candidates = candidate_crud.get_available(db, field_type, min_experience, max_age)
    return candidates


@router.post("/{candidate_id}/recalculate", response_model=CandidateResponse)
def recalculate_candidate_data(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """
    Recalculate auto-calculated fields from posting records:
    - Age (from date_of_birth)
    - Experience by field (from posting history)
    - Last posting field and date
    """
    candidate = candidate_crud.get(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")

    updated = candidate_crud.update_from_postings(db, candidate_id)
    if not updated:
        raise HTTPException(status_code=400, detail="Failed to recalculate candidate data")

    return updated


@router.get("/{candidate_id}/field-experience", response_model=dict)
def get_candidate_field_experience(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """Get detailed breakdown of candidate's experience by field type"""
    result = candidate_crud.get_field_experience(db, candidate_id)
    if not result:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return result
