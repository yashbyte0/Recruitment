"""
Deployment Request CRUD Operations
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.deployment import DeploymentRequest, DeploymentRecommendation
from app.schemas.deployment import DeploymentRequestCreate, DeploymentRequestUpdate


class DeploymentRequestCRUD:
    """CRUD operations for deployment requests"""

    def get(self, db: Session, request_id: str) -> Optional[DeploymentRequest]:
        """Get a deployment request by ID"""
        return db.query(DeploymentRequest).filter(DeploymentRequest.id == request_id).first()

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100
    ) -> tuple[List[DeploymentRequest], int]:
        """Get multiple deployment requests with pagination"""
        query = db.query(DeploymentRequest)

        total = query.count()
        requests = query.order_by(DeploymentRequest.created_at.desc()).offset(skip).limit(limit).all()

        return list(requests), total

    def create(self, db: Session, obj_in: DeploymentRequestCreate) -> DeploymentRequest:
        """Create a new deployment request"""
        db_obj = DeploymentRequest(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: DeploymentRequest,
        obj_in: DeploymentRequestUpdate
    ) -> DeploymentRequest:
        """Update a deployment request"""
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, request_id: str) -> Optional[DeploymentRequest]:
        """Delete a deployment request"""
        obj = self.get(db, request_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj


class DeploymentRecommendationCRUD:
    """CRUD operations for deployment recommendations"""

    def get_by_request(
        self,
        db: Session,
        request_id: str
    ) -> List[DeploymentRecommendation]:
        """Get all recommendations for a deployment request"""
        return db.query(DeploymentRecommendation).filter(
            DeploymentRecommendation.deployment_request_id == request_id
        ).order_by(DeploymentRecommendation.match_score.desc()).all()

    def create_many(
        self,
        db: Session,
        recommendations: List[dict]
    ) -> List[DeploymentRecommendation]:
        """Create multiple recommendations"""
        db_objs = [DeploymentRecommendation(**rec) for rec in recommendations]
        db.add_all(db_objs)
        db.commit()
        for obj in db_objs:
            db.refresh(obj)
        return db_objs

    def delete_by_request(
        self,
        db: Session,
        request_id: str
    ) -> int:
        """Delete all recommendations for a deployment request"""
        count = db.query(DeploymentRecommendation).filter(
            DeploymentRecommendation.deployment_request_id == request_id
        ).delete()
        db.commit()
        return count


# Singleton instances
deployment_request_crud = DeploymentRequestCRUD()
deployment_recommendation_crud = DeploymentRecommendationCRUD()
