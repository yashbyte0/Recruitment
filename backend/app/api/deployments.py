"""
Deployment Requests API Endpoints
"""
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.crud.deployment import deployment_request_crud
from app.schemas.deployment import (
    DeploymentRequestCreate, DeploymentRequestUpdate, DeploymentRequestResponse
)
from app.models.enums import DeploymentStatusEnum

router = APIRouter()


@router.get("", response_model=list[DeploymentRequestResponse])
def list_deployment_requests(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    db: Session = Depends(get_db)
):
    """List all deployment requests"""
    requests, _ = deployment_request_crud.get_multi(db, skip, limit)
    return requests


@router.get("/{request_id}", response_model=DeploymentRequestResponse)
def get_deployment_request(
    request_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific deployment request by ID"""
    request = deployment_request_crud.get(db, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Deployment request not found")
    return request


@router.post("", response_model=DeploymentRequestResponse, status_code=201)
def create_deployment_request(
    request_data: DeploymentRequestCreate,
    db: Session = Depends(get_db)
):
    """Create a new deployment request"""
    return deployment_request_crud.create(db, request_data)


@router.put("/{request_id}", response_model=DeploymentRequestResponse)
def update_deployment_request(
    request_id: str,
    request_data: DeploymentRequestUpdate,
    db: Session = Depends(get_db)
):
    """Update a deployment request"""
    request = deployment_request_crud.get(db, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Deployment request not found")
    return deployment_request_crud.update(db, request, request_data)


@router.patch("/{request_id}/status", response_model=DeploymentRequestResponse)
def update_deployment_request_status(
    request_id: str,
    status: DeploymentStatusEnum,
    db: Session = Depends(get_db)
):
    """Update the status of a deployment request"""
    request = deployment_request_crud.get(db, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Deployment request not found")
    request.status = status
    db.commit()
    db.refresh(request)
    return request


@router.delete("/{request_id}", status_code=204)
def delete_deployment_request(
    request_id: str,
    db: Session = Depends(get_db)
):
    """Delete a deployment request"""
    request = deployment_request_crud.get(db, request_id)
    if not request:
        raise HTTPException(status_code=404, detail="Deployment request not found")
    deployment_request_crud.delete(db, request_id)
    return None
