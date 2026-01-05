"""
Posting CRUD Operations
"""
from typing import List, Optional
from datetime import date
from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.models.posting import Posting
from app.models.candidate import Candidate
from app.models.enums import CandidateStatusEnum
from app.schemas.posting import PostingCreate, PostingUpdate


class PostingCRUD:
    """CRUD operations for postings"""

    def get(self, db: Session, posting_id: str) -> Optional[Posting]:
        """Get a posting by ID"""
        return db.query(Posting).filter(Posting.id == posting_id).first()

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        candidate_id: Optional[str] = None
    ) -> tuple[List[Posting], int]:
        """Get multiple postings with pagination"""
        query = db.query(Posting)

        if candidate_id:
            query = query.filter(Posting.candidate_id == candidate_id)

        total = query.count()
        postings = query.order_by(Posting.start_date.desc()).offset(skip).limit(limit).all()

        return list(postings), total

    def get_candidate_history(
        self,
        db: Session,
        candidate_id: str
    ) -> tuple[List[Posting], Optional[Candidate]]:
        """Get posting history for a candidate with candidate details"""
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()

        postings = db.query(Posting).filter(
            Posting.candidate_id == candidate_id
        ).order_by(Posting.start_date.desc()).all()

        return list(postings), candidate

    def get_location_count(
        self,
        db: Session,
        candidate_id: str,
        location_name: str
    ) -> int:
        """Count how many times a candidate was posted to a location"""
        return db.query(Posting).filter(
            and_(
                Posting.candidate_id == candidate_id,
                Posting.location_name == location_name
            )
        ).count()

    def create(self, db: Session, obj_in: PostingCreate) -> Posting:
        """Create a new posting"""
        db_obj = Posting(
            location_name=obj_in.location_name,
            field_type=obj_in.field_type,
            start_date=obj_in.start_date,
            end_date=obj_in.end_date,
            is_active=obj_in.is_active,
            candidate_id=obj_in.candidate_id
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: Posting,
        obj_in: PostingUpdate
    ) -> Posting:
        """Update a posting"""
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, posting_id: str) -> Optional[Posting]:
        """Delete a posting"""
        obj = self.get(db, posting_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj

    def get_active_by_candidate(self, db: Session, candidate_id: str) -> Optional[Posting]:
        """Get active posting for a candidate"""
        return db.query(Posting).filter(
            and_(
                Posting.candidate_id == candidate_id,
                Posting.is_active == True
            )
        ).first()

    def create_with_status_update(self, db: Session, obj_in: PostingCreate) -> Posting:
        """
        Create posting and automatically update candidate status.

        Rules:
        - Validates candidate doesn't already have an active posting
        - Sets candidate to DEPLOYED if posting is active without end_date
        - Recalculates candidate's experience_by_field and last_posting fields
        """
        # Check if candidate already has an active posting
        existing_active = self.get_active_by_candidate(db, obj_in.candidate_id)
        if existing_active:
            raise ValueError("Candidate already has an active posting")

        # Create the posting
        db_obj = Posting(
            location_name=obj_in.location_name,
            field_type=obj_in.field_type,
            start_date=obj_in.start_date,
            end_date=obj_in.end_date,
            is_active=obj_in.is_active,
            candidate_id=obj_in.candidate_id
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)

        # Update candidate status based on posting
        candidate = db.query(Candidate).filter(Candidate.id == obj_in.candidate_id).first()
        if db_obj.is_active and not db_obj.end_date:
            candidate.current_status = CandidateStatusEnum.DEPLOYED

        # Recalculate candidate's posting fields
        from app.crud.candidate import candidate_crud
        candidate_crud.recalculate_experience(db, str(candidate.id))

        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update_with_status_update(
        self, db: Session, db_obj: Posting, obj_in: PostingUpdate
    ) -> Posting:
        """
        Update posting and automatically manage candidate status.

        Rules:
        - Sets candidate to DEPLOYED when posting becomes active without end_date
        - Sets candidate to AVAILABLE when active posting ends
        - Recalculates candidate's experience_by_field and last_posting fields
        """
        # Track if posting was active before update
        was_active = db_obj.is_active and not db_obj.end_date

        # Apply updates
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)

        db.commit()
        db.refresh(db_obj)

        # Update candidate status
        candidate = db.query(Candidate).filter(Candidate.id == db_obj.candidate_id).first()
        is_now_active = db_obj.is_active and not db_obj.end_date

        if was_active and not is_now_active:
            # Posting ended - set to AVAILABLE
            candidate.current_status = CandidateStatusEnum.AVAILABLE
        elif not was_active and is_now_active:
            # Posting activated - set to DEPLOYED
            candidate.current_status = CandidateStatusEnum.DEPLOYED

        # Recalculate candidate's posting fields
        from app.crud.candidate import candidate_crud
        candidate_crud.recalculate_experience(db, str(candidate.id))

        db.commit()
        db.refresh(db_obj)
        return db_obj

    def end_active_posting(self, db: Session, candidate_id: str, end_date: date) -> Optional[Posting]:
        """
        End the active posting for a candidate and update status to AVAILABLE.

        Args:
            db: Database session
            candidate_id: ID of the candidate
            end_date: Date when the posting ended

        Returns:
            The updated posting or None if no active posting found
        """
        active = self.get_active_by_candidate(db, candidate_id)
        if not active:
            return None

        # End the posting
        active.end_date = end_date
        active.is_active = False

        # Update candidate status
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        candidate.current_status = CandidateStatusEnum.AVAILABLE

        # Recalculate candidate's posting fields
        from app.crud.candidate import candidate_crud
        candidate_crud.recalculate_experience(db, candidate_id)

        db.commit()
        db.refresh(active)
        return active


# Singleton instance
posting_crud = PostingCRUD()
