"""
Course CRUD Operations
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.models.course import Course, CourseCompletion
from app.schemas.course import CourseCreate, CourseUpdate, CourseCompletionCreate, CourseCompletionUpdate


class CourseCRUD:
    """CRUD operations for courses"""

    def get(self, db: Session, course_id: str) -> Optional[Course]:
        """Get a course by ID"""
        return db.query(Course).filter(Course.course_id == course_id).first()

    def get_multi(
        self,
        db: Session,
        skip: int = 0,
        limit: int = 100,
        is_active: bool = True
    ) -> tuple[List[Course], int]:
        """Get multiple courses with pagination"""
        query = db.query(Course).filter(Course.is_active == True) if is_active else db.query(Course)

        total = query.count()
        courses = query.offset(skip).limit(limit).all()

        return list(courses), total

    def create(self, db: Session, obj_in: CourseCreate) -> Course:
        """Create a new course"""
        db_obj = Course(**obj_in.model_dump())
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: Course,
        obj_in: CourseUpdate
    ) -> Course:
        """Update a course"""
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, course_id: str) -> Optional[Course]:
        """Delete a course"""
        obj = self.get(db, course_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj


class CourseCompletionCRUD:
    """CRUD operations for course completions"""

    def get(self, db: Session, completion_id: str) -> Optional[CourseCompletion]:
        """Get a course completion by ID"""
        return db.query(CourseCompletion).filter(CourseCompletion.id == completion_id).first()

    def get_by_candidate(
        self,
        db: Session,
        candidate_id: str
    ) -> List[CourseCompletion]:
        """Get all course completions for a candidate"""
        return db.query(CourseCompletion).filter(
            CourseCompletion.candidate_id == candidate_id
        ).order_by(CourseCompletion.completion_date.desc()).all()

    def create(self, db: Session, obj_in: CourseCompletionCreate, candidate_id: str) -> CourseCompletion:
        """Create a new course completion"""
        db_obj = CourseCompletion(
            **obj_in.model_dump(),
            candidate_id=candidate_id
        )
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        db_obj: CourseCompletion,
        obj_in: CourseCompletionUpdate
    ) -> CourseCompletion:
        """Update a course completion"""
        update_data = obj_in.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(db_obj, field, value)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def delete(self, db: Session, completion_id: str) -> Optional[CourseCompletion]:
        """Delete a course completion"""
        obj = self.get(db, completion_id)
        if obj:
            db.delete(obj)
            db.commit()
        return obj


# Singleton instances
course_crud = CourseCRUD()
course_completion_crud = CourseCompletionCRUD()
