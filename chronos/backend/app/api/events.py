from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta
from app.database import get_db
from app import models, schemas
from app.utils.ics_generator import generate_ics

router = APIRouter(prefix="/events", tags=["events"])

@router.get("/", response_model=List[schemas.Event])
def get_events(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    db: Session = Depends(get_db)
):
    try:
        query = db.query(models.Event)

        if start_date:
            query = query.filter(models.Event.start_time >= start_date)
        if end_date:
            query = query.filter(models.Event.end_time <= end_date)

        events = query.order_by(models.Event.start_time).all()

        all_events = []
        for event in events:
            if event.is_recurring and event.recurrence_rule:
                expanded = expand_recurring_event(event, start_date, end_date)
                all_events.extend(expanded)
            else:
                all_events.append(event)

        return all_events
    except Exception as e:
        print(f"Error in get_events: {e}")
        import traceback
        traceback.print_exc()
        raise

@router.post("/", response_model=schemas.Event)
def create_event(event: schemas.EventCreate, db: Session = Depends(get_db)):
    db_event = models.Event(**event.dict())
    db.add(db_event)
    db.commit()
    db.refresh(db_event)
    return db_event

@router.get("/{event_id}", response_model=schemas.Event)
def get_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event

@router.put("/{event_id}", response_model=schemas.Event)
def update_event(event_id: int, event: schemas.EventUpdate, db: Session = Depends(get_db)):
    db_event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not db_event:
        raise HTTPException(status_code=404, detail="Event not found")

    update_data = event.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_event, field, value)

    db.commit()
    db.refresh(db_event)
    return db_event

@router.delete("/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(models.Event).filter(models.Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")

    db.delete(event)
    db.commit()
    return {"message": "Event deleted successfully"}

@router.get("/export/ics")
def export_events_to_ics(db: Session = Depends(get_db)):
    events = db.query(models.Event).all()
    ics_content = generate_ics(events)

    return Response(
        content=ics_content,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f"attachment; filename=chronos_events_{datetime.now().strftime('%Y%m%d')}.ics"
        }
    )

def expand_recurring_event(event, start_date, end_date):
    """Expand a recurring event into individual occurrences."""
    expanded_events = []

    if not event.recurrence_rule:
        return [event]

    current_date = event.start_time.date()
    end_recurrence = event.recurrence_end_date.date() if event.recurrence_end_date else (
        end_date.date() if end_date else (current_date + timedelta(days=365))
    )

    # Helper function to create event copy with all required attributes
    def create_event_copy(event, new_start_time, new_end_time):
        return schemas.Event(
            id=event.id,
            title=event.title,
            description=event.description,
            start_time=new_start_time,
            end_time=new_end_time,
            location=event.location,
            is_recurring=event.is_recurring,
            recurrence_rule=event.recurrence_rule,
            recurrence_end_date=event.recurrence_end_date,
            created_at=event.created_at,
            updated_at=event.updated_at
        )

    if event.recurrence_rule == "daily":
        delta = timedelta(days=1)
        while current_date <= end_recurrence:
            if not start_date or current_date >= start_date.date():
                time_diff = event.end_time - event.start_time
                new_start = datetime.combine(current_date, event.start_time.time())
                new_end = new_start + time_diff
                expanded_events.append(create_event_copy(event, new_start, new_end))
            current_date += delta

    elif event.recurrence_rule == "weekly":
        delta = timedelta(weeks=1)
        while current_date <= end_recurrence:
            if not start_date or current_date >= start_date.date():
                time_diff = event.end_time - event.start_time
                new_start = datetime.combine(current_date, event.start_time.time())
                new_end = new_start + time_diff
                expanded_events.append(create_event_copy(event, new_start, new_end))
            current_date += delta

    elif event.recurrence_rule in ["MWF", "MW", "TT", "weekdays"]:
        weekday_map = {
            "MWF": [0, 2, 4],  # Monday, Wednesday, Friday
            "MW": [0, 2],      # Monday, Wednesday
            "TT": [1, 3],      # Tuesday, Thursday
            "weekdays": [0, 1, 2, 3, 4],  # Monday through Friday
        }
        target_weekdays = weekday_map.get(event.recurrence_rule, [])

        while current_date <= end_recurrence:
            if current_date.weekday() in target_weekdays:
                if not start_date or current_date >= start_date.date():
                    time_diff = event.end_time - event.start_time
                    new_start = datetime.combine(current_date, event.start_time.time())
                    new_end = new_start + time_diff
                    expanded_events.append(create_event_copy(event, new_start, new_end))
            current_date += timedelta(days=1)

    else:
        # Unknown recurrence rule, just return the original event
        return [event]

    return expanded_events if expanded_events else [event]