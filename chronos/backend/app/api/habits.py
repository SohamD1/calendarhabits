from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime
from app.database import get_db
from app import models, schemas

router = APIRouter(prefix="/habits", tags=["habits"])

@router.get("/", response_model=List[schemas.HabitWithStatus])
def get_habits(
    include_inactive: bool = False,
    check_date: date = None,
    db: Session = Depends(get_db)
):
    if check_date is None:
        check_date = date.today()

    query = db.query(models.Habit)
    if not include_inactive:
        query = query.filter(models.Habit.is_active == True)

    habits = query.all()

    habits_with_status = []
    for habit in habits:
        completion = db.query(models.HabitCompletion).filter(
            models.HabitCompletion.habit_id == habit.id,
            models.HabitCompletion.completion_date == check_date
        ).first()

        habit_dict = {
            "id": habit.id,
            "title": habit.title,
            "description": habit.description,
            "is_active": habit.is_active,
            "created_at": habit.created_at,
            "updated_at": habit.updated_at,
            "is_completed_today": completion is not None
        }
        habits_with_status.append(schemas.HabitWithStatus(**habit_dict))

    return habits_with_status

@router.post("/", response_model=schemas.Habit)
def create_habit(habit: schemas.HabitCreate, db: Session = Depends(get_db)):
    existing_habit = db.query(models.Habit).filter(
        models.Habit.title == habit.title,
        models.Habit.is_active == True
    ).first()

    if existing_habit:
        raise HTTPException(status_code=400, detail="An active habit with this title already exists")

    db_habit = models.Habit(**habit.dict())
    db.add(db_habit)
    db.commit()
    db.refresh(db_habit)
    return db_habit

@router.get("/{habit_id}", response_model=schemas.Habit)
def get_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(models.Habit).filter(models.Habit.id == habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")
    return habit

@router.put("/{habit_id}", response_model=schemas.Habit)
def update_habit(habit_id: int, habit: schemas.HabitUpdate, db: Session = Depends(get_db)):
    db_habit = db.query(models.Habit).filter(models.Habit.id == habit_id).first()
    if not db_habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    update_data = habit.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_habit, field, value)

    db_habit.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(db_habit)
    return db_habit

@router.delete("/{habit_id}")
def deactivate_habit(habit_id: int, db: Session = Depends(get_db)):
    habit = db.query(models.Habit).filter(models.Habit.id == habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    habit.is_active = False
    habit.updated_at = datetime.utcnow()
    db.commit()
    return {"message": "Habit deactivated successfully"}

@router.post("/{habit_id}/complete", response_model=schemas.HabitCompletion)
def mark_habit_complete(
    habit_id: int,
    completion: schemas.HabitCompletionCreate,
    completion_date: date = None,
    db: Session = Depends(get_db)
):
    if completion_date is None:
        completion_date = date.today()

    habit = db.query(models.Habit).filter(models.Habit.id == habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    existing_completion = db.query(models.HabitCompletion).filter(
        models.HabitCompletion.habit_id == habit_id,
        models.HabitCompletion.completion_date == completion_date
    ).first()

    if existing_completion:
        raise HTTPException(status_code=400, detail="Habit already marked as complete for this date")

    db_completion = models.HabitCompletion(
        habit_id=habit_id,
        completion_date=completion_date,
        notes=completion.notes
    )
    db.add(db_completion)
    db.commit()
    db.refresh(db_completion)
    return db_completion

@router.delete("/{habit_id}/complete")
def unmark_habit_complete(
    habit_id: int,
    completion_date: date = None,
    db: Session = Depends(get_db)
):
    if completion_date is None:
        completion_date = date.today()

    completion = db.query(models.HabitCompletion).filter(
        models.HabitCompletion.habit_id == habit_id,
        models.HabitCompletion.completion_date == completion_date
    ).first()

    if not completion:
        raise HTTPException(status_code=404, detail="Completion record not found")

    db.delete(completion)
    db.commit()
    return {"message": "Habit completion removed successfully"}

@router.get("/{habit_id}/history", response_model=List[schemas.HabitCompletion])
def get_habit_history(
    habit_id: int,
    start_date: date = None,
    end_date: date = None,
    db: Session = Depends(get_db)
):
    habit = db.query(models.Habit).filter(models.Habit.id == habit_id).first()
    if not habit:
        raise HTTPException(status_code=404, detail="Habit not found")

    query = db.query(models.HabitCompletion).filter(
        models.HabitCompletion.habit_id == habit_id
    )

    if start_date:
        query = query.filter(models.HabitCompletion.completion_date >= start_date)
    if end_date:
        query = query.filter(models.HabitCompletion.completion_date <= end_date)

    completions = query.order_by(models.HabitCompletion.completion_date.desc()).all()
    return completions