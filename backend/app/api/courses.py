"""
Courses API Endpoints
"""
from sqlalchemy.orm import Session
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.crud.course import course_crud, course_completion_crud
from app.schemas.course import (
    CourseCreate, CourseUpdate, CourseResponse, CourseCompletionCreate,
    CourseCompletionUpdate, CourseCompletionResponse, CourseWithCompletionsResponse
)

router = APIRouter()


# Course endpoints
@router.get("", response_model=list[CourseResponse])
def list_courses(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=200),
    is_active: bool = True,
    db: Session = Depends(get_db)
):
    """List all courses"""
    courses, _ = course_crud.get_multi(db, skip, limit, is_active)
    return courses


@router.get("/{course_id}", response_model=CourseResponse)
def get_course(
    course_id: str,
    db: Session = Depends(get_db)
):
    """Get a specific course by ID"""
    course = course_crud.get(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course


@router.post("", response_model=CourseResponse, status_code=201)
def create_course(
    course_data: CourseCreate,
    db: Session = Depends(get_db)
):
    """Create a new course"""
    return course_crud.create(db, course_data)


@router.put("/{course_id}", response_model=CourseResponse)
def update_course(
    course_id: str,
    course_data: CourseUpdate,
    db: Session = Depends(get_db)
):
    """Update a course"""
    course = course_crud.get(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return course_crud.update(db, course, course_data)


@router.delete("/{course_id}", status_code=204)
def delete_course(
    course_id: str,
    db: Session = Depends(get_db)
):
    """Delete a course"""
    course = course_crud.get(db, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    course_crud.delete(db, course_id)
    return None


# Course Completion endpoints
@router.get("/candidate/{candidate_id}", response_model=list[CourseCompletionResponse])
def get_candidate_courses(
    candidate_id: str,
    db: Session = Depends(get_db)
):
    """Get all course completions for a candidate"""
    completions = course_completion_crud.get_by_candidate(db, candidate_id)
    return completions


@router.post("/candidate/{candidate_id}/courses", response_model=CourseCompletionResponse, status_code=201)
def add_course_completion(
    candidate_id: str,
    completion_data: CourseCompletionCreate,
    db: Session = Depends(get_db)
):
    """Add a course completion for a candidate"""
    return course_completion_crud.create(db, completion_data, candidate_id)


@router.put("/candidate/{candidate_id}/courses/{completion_id}", response_model=CourseCompletionResponse)
def update_course_completion(
    candidate_id: str,
    completion_id: str,
    completion_data: CourseCompletionUpdate,
    db: Session = Depends(get_db)
):
    """Update a course completion"""
    completion = course_completion_crud.get(db, completion_id)
    if not completion:
        raise HTTPException(status_code=404, detail="Course completion not found")
    if str(completion.candidate_id) != candidate_id:
        raise HTTPException(status_code=400, detail="Candidate ID mismatch")
    return course_completion_crud.update(db, completion, completion_data)


@router.delete("/candidate/{candidate_id}/courses/{completion_id}", status_code=204)
def delete_course_completion(
    candidate_id: str,
    completion_id: str,
    db: Session = Depends(get_db)
):
    """Delete a course completion"""
    completion = course_completion_crud.get(db, completion_id)
    if not completion:
        raise HTTPException(status_code=404, detail="Course completion not found")
    if str(completion.candidate_id) != candidate_id:
        raise HTTPException(status_code=400, detail="Candidate ID mismatch")
    course_completion_crud.delete(db, completion_id)
    return None
