"""
Postings API Endpoints
"""
from typing import Optional
from datetime import date
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Query, Body

from app.database import get_db
from app.crud.posting import posting_crud
from app.schemas.posting import (
    PostingCreate, PostingUpdate, PostingResponse, PostingHistoryResponse
)

router = APIRouter()


@router.get("", response_model=list[PostingResponse])
def list_postings(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    candidate_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """List all postings with optional filter by candidate"""
    postings, _ = posting_crud.get_multi(db, skip, limit, candidate_id)
    return postings


@router.get("/candidate/{candidate_id}/history", response_model=PostingHistoryResponse)
def get_candidate_posting_history(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """Get complete posting history for a candidate"""
    postings, candidate = posting_crud.get_candidate_history(db, candidate_id)
    if not candidate:
        raise HTTPException(status_code=404, detail="Candidate not found")
    return PostingHistoryResponse(
        candidate_id=candidate.id,
        candidate_name=candidate.name,
        postings=postings,
        total_postings=len(postings)
    )


@router.get("/{posting_id}", response_model=PostingResponse)
def get_posting(
    posting_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific posting by ID"""
    posting = posting_crud.get(db, posting_id)
    if not posting:
        raise HTTPException(status_code=404, detail="Posting not found")
    return posting


@router.post("", response_model=PostingResponse, status_code=201)
def create_posting(
    posting_data: PostingCreate,
    db: Session = Depends(get_db)
):
    """Create a new posting"""
    return posting_crud.create(db, posting_data)


@router.put("/{posting_id}", response_model=PostingResponse)
def update_posting(
    posting_id: str,
    posting_data: PostingUpdate,
    db: Session = Depends(get_db)
):
    """Update a posting"""
    posting = posting_crud.get(db, posting_id)
    if not posting:
        raise HTTPException(status_code=404, detail="Posting not found")
    return posting_crud.update(db, posting, posting_data)


@router.delete("/{posting_id}", status_code=204)
def delete_posting(
    posting_id: str,
    db: Session = Depends(get_db)
):
    """Delete a posting"""
    posting = posting_crud.get(db, posting_id)
    if not posting:
        raise HTTPException(status_code=404, detail="Posting not found")
    posting_crud.delete(db, posting_id)
    return None


# New endpoints with automatic candidate status management

@router.post("/with-status", response_model=PostingResponse, status_code=201)
def create_posting_with_status(
    posting_data: PostingCreate,
    db: Session = Depends(get_db)
):
    """
    Create a new posting and automatically update candidate status.

    - Validates candidate doesn't already have an active posting
    - Sets candidate to DEPLOYED if posting is active without end_date
    - Recalculates candidate's experience_by_field and last_posting fields
    """
    try:
        return posting_crud.create_with_status_update(db, posting_data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{posting_id}/with-status", response_model=PostingResponse)
def update_posting_with_status(
    posting_id: str,
    posting_data: PostingUpdate,
    db: Session = Depends(get_db)
):
    """
    Update a posting and automatically manage candidate status.

    - Sets candidate to DEPLOYED when posting becomes active without end_date
    - Sets candidate to AVAILABLE when active posting ends
    - Recalculates candidate's experience_by_field and last_posting fields
    """
    posting = posting_crud.get(db, posting_id)
    if not posting:
        raise HTTPException(status_code=404, detail="Posting not found")
    return posting_crud.update_with_status_update(db, posting, posting_data)


@router.post("/end/{candidate_id}", response_model=PostingResponse)
def end_candidate_posting(
    candidate_id: str,
    end_date: date = Body(default=date.today()),
    db: Session = Depends(get_db)
):
    """
    End the active posting for a candidate and set status to AVAILABLE.

    This endpoint:
    - Finds the active posting for the candidate
    - Sets the end_date and marks posting as inactive
    - Changes candidate status to AVAILABLE
    - Recalculates candidate's experience_by_field and last_posting fields
    """
    result = posting_crud.end_active_posting(db, candidate_id, end_date)
    if not result:
        raise HTTPException(status_code=404, detail="No active posting found for candidate")
    return result
