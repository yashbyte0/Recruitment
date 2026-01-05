"""
Candidate CRUD Operations
"""
from typing import List, Optional, Dict
from sqlalchemy import select, and_, func
from sqlalchemy.orm import Session
from datetime import date, datetime

from app.models.candidate import Candidate
from app.models.posting import Posting
from app.models.enums import CandidateStatusEnum, FieldTypeEnum
from app.schemas.candidate import CandidateCreate, CandidateUpdate


class CandidateCRUD:
    """CRUD operations for candidates"""

    def get(self, db: Session, candidate_id: str) -> Optional[Candidate]:
        """Get a candidate by ID"""
        return db.query(Candidate).filter(Candidate.id == candidate_id).first()

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        status: Optional[CandidateStatusEnum] = None
    ) -> tuple[List[Candidate], int]:
        """Get multiple candidates with pagination"""
        query = db.query(Candidate)

        if status:
            query = query.filter(Candidate.current_status == status)

        total = query.count()
        candidates = query.offset(skip).limit(limit).all()

        return list(candidates), total

    def create(self, db: Session, obj_in: CandidateCreate) -> Candidate:
        """
        Create a new candidate with auto-calculations.

        Auto-calculates:
        - age from date_of_birth
        - experience_by_field, last_posting_field, last_posting_date from posting records
        """
        db_obj = Candidate(**obj_in.model_dump())

        # Auto-calculate age from date_of_birth
        if db_obj.date_of_birth and not db_obj.age:
            today = date.today()
            db_obj.age = today.year - db_obj.date_of_birth.year - (
                (today.month, today.day) < (db_obj.date_of_birth.month, db_obj.date_of_birth.day)
            )

        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)

        # Calculate experience_by_field, last_posting_field, last_posting_date from postings
        self.recalculate_experience(db, str(db_obj.id))

        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: Candidate,
        obj_in: CandidateUpdate
    ) -> Candidate:
        """
        Update a candidate with auto-recalculations.

        Auto-recalculates age if date_of_birth changes.
        Ignores last_posting_field and last_posting_date (DB-calculated only).
        """
        update_data = obj_in.model_dump(exclude_unset=True)

        # Check if date_of_birth is being updated
        dob_updated = 'date_of_birth' in update_data and update_data['date_of_birth'] != db_obj.date_of_birth

        # Apply updates (last_posting_field and last_posting_date are not in CandidateUpdate)
        for field, value in update_data.items():
            setattr(db_obj, field, value)

        # Recalculate age if DOB changed
        if dob_updated and db_obj.date_of_birth:
            today = date.today()
            db_obj.age = today.year - db_obj.date_of_birth.year - (
                (today.month, today.day) < (db_obj.date_of_birth.month, db_obj.date_of_birth.day)
            )

        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, candidate_id: str) -> Optional[Candidate]:
        """Delete a candidate"""
        obj = self.get(db, candidate_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj

    def get_available(
        self,
        db: Session,
        field_type: Optional[str] = None,
        min_experience: Optional[int] = None,
        max_age: Optional[int] = None
    ) -> List[Candidate]:
        """Get available candidates based on criteria"""
        query = db.query(Candidate).filter(Candidate.current_status == CandidateStatusEnum.AVAILABLE)

        if min_experience is not None:
            query = query.filter(Candidate.experience_years >= min_experience)

        if max_age is not None:
            query = query.filter(Candidate.age <= max_age)

        return list(query.all())

    def recalculate_age(self, db: Session, candidate_id: str) -> Optional[Candidate]:
        """
        Recalculate age from date_of_birth and update the candidate record.

        Args:
            db: Database session
            candidate_id: ID of the candidate to update

        Returns:
            Updated candidate or None if not found
        """
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate or not candidate.date_of_birth:
            return None

        # Calculate age from date_of_birth
        today = date.today()
        age = today.year - candidate.date_of_birth.year - (
            (today.month, today.day) < (candidate.date_of_birth.month, candidate.date_of_birth.day)
        )

        candidate.age = age
        db.commit()
        db.refresh(candidate)
        return candidate

    def recalculate_experience(self, db: Session, candidate_id: str) -> Optional[Candidate]:
        """
        Recalculate experience_by_field from posting records and update the candidate.

        This analyzes all posting records for the candidate and calculates:
        - Years spent in each field type (HIGH_ALTITUDE, ON_FIELD, PEACE)
        - Last posting field
        - Last posting date

        Args:
            db: Database session
            candidate_id: ID of the candidate to update

        Returns:
            Updated candidate or None if not found
        """
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            return None

        # Get all postings for this candidate
        postings = db.query(Posting).filter(
            Posting.candidate_id == candidate_id
        ).order_by(Posting.start_date.desc()).all()

        # Initialize experience counters
        experience_by_field = {
            "HIGH_ALTITUDE": 0,
            "ON_FIELD": 0,
            "PEACE": 0
        }

        last_posting_field = None
        last_posting_date = None

        for posting in postings:
            field_type = posting.field_type.value if hasattr(posting.field_type, 'value') else str(posting.field_type)

            # Calculate duration for this posting
            start_date = posting.start_date
            end_date = posting.end_date if posting.end_date else date.today()

            # Calculate years (partial years count proportionally)
            years = (end_date.year - start_date.year) + (
                (end_date.month - start_date.month) / 12
            ) + (
                (end_date.day - start_date.day) / 365
            )
            years = round(years, 2)

            # Add to appropriate field experience
            if field_type in experience_by_field:
                experience_by_field[field_type] += years

            # Track last posting
            if last_posting_date is None or posting.start_date > last_posting_date:
                last_posting_field = posting.field_type
                last_posting_date = posting.start_date

        # Round all experiences to 1 decimal place
        for field in experience_by_field:
            experience_by_field[field] = round(experience_by_field[field], 1)

        # Update candidate
        candidate.experience_by_field = experience_by_field
        candidate.last_posting_field = last_posting_field
        candidate.last_posting_date = last_posting_date

        db.commit()
        db.refresh(candidate)
        return candidate

    def get_field_experience(self, db: Session, candidate_id: str) -> Optional[Dict[str, any]]:
        """
        Get the experience breakdown by field for a candidate.

        Args:
            db: Database session
            candidate_id: ID of the candidate

        Returns:
            Dict with experience by field or None if candidate not found
        """
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if not candidate:
            return None

        return {
            "candidate_id": str(candidate.id),
            "candidate_name": candidate.name,
            "experience_by_field": candidate.experience_by_field or {
                "HIGH_ALTITUDE": 0,
                "ON_FIELD": 0,
                "PEACE": 0
            },
            "last_posting_field": candidate.last_posting_field.value if candidate.last_posting_field else None,
            "last_posting_date": candidate.last_posting_date.isoformat() if candidate.last_posting_date else None,
            "total_experience_years": candidate.experience_years
        }

    def update_from_postings(self, db: Session, candidate_id: str) -> Optional[Candidate]:
        """
        Update all auto-calculated fields from posting records.

        This is a convenience method that calls both recalculate_age
        and recalculate_experience.

        Args:
            db: Database session
            candidate_id: ID of the candidate to update

        Returns:
            Updated candidate or None if not found
        """
        self.recalculate_age(db, candidate_id)
        return self.recalculate_experience(db, candidate_id)

    def bulk_recalculate_all(self, db: Session) -> Dict[str, any]:
        """
        Recalculate experience and age for all candidates.

        Useful for data migration or after bulk imports.

        Args:
            db: Database session

        Returns:
            Summary dict with counts of updated records
        """
        candidates = db.query(Candidate).all()

        updated_count = 0
        failed_count = 0

        for candidate in candidates:
            try:
                self.update_from_postings(db, str(candidate.id))
                updated_count += 1
            except Exception as e:
                failed_count += 1

        return {
            "total_candidates": len(candidates),
            "updated": updated_count,
            "failed": failed_count
        }


# Singleton instance
candidate_crud = CandidateCRUD()
