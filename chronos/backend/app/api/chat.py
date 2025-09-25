from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from typing import Optional, List, Dict, Any
from app.database import get_db
from app import models, schemas
from app.services.claude_service import ClaudeService

router = APIRouter(prefix="/chat", tags=["chat"])

claude_service = ClaudeService()

@router.post("/", response_model=schemas.ChatResponse)
async def process_chat(message: schemas.ChatMessage, db: Session = Depends(get_db)):
    try:
        existing_events = db.query(models.Event).filter(
            models.Event.start_time >= datetime.now()
        ).all()

        events_dict = [
            {
                "id": e.id,
                "title": e.title,
                "start_time": e.start_time.isoformat(),
                "end_time": e.end_time.isoformat(),
                "description": e.description
            }
            for e in existing_events
        ]

        claude_response = claude_service.process_chat_message(message.message, events_dict)

        # Debug logging
        print(f"User message: {message.message}")
        print(f"Claude response: {claude_response}")

        intent = claude_response.get("intent", "general_response")
        details = claude_response.get("details", {})
        response_message = claude_response.get("message", "I processed your request.")

        action_result = None

        if intent == "schedule_event":
            action_result = handle_schedule_event(details, db)
        elif intent == "modify_instance":
            action_result = handle_modify_instance(details, db)
        elif intent == "modify_series":
            action_result = handle_modify_series(details, db)
        elif intent == "update_event":
            action_result = handle_update_event(details, db)
        elif intent == "delete_event":
            action_result = handle_delete_event(details, db)
        elif intent == "delete_instance":
            action_result = handle_delete_instance(details, db)
        elif intent == "query_events":
            action_result = handle_query_events(details, db)
        elif intent == "create_habit":
            action_result = handle_create_habit(details, db)
        elif intent == "complete_habit":
            action_result = handle_complete_habit(details, db)
        elif intent == "uncomplete_habit":
            action_result = handle_uncomplete_habit(details, db)
        elif intent == "delete_habit":
            action_result = handle_delete_habit(details, db)
        elif intent == "query_habits":
            action_result = handle_query_habits(details, db)
        elif intent == "find_time_slot":
            action_result = handle_find_time_slot(details, events_dict, claude_service, db)
        elif intent == "detect_conflicts":
            action_result = handle_detect_conflicts(details, db)
        elif intent == "bulk_delete":
            action_result = handle_bulk_delete(details, db)

        if action_result and "error" in action_result:
            response_message = f"Error: {action_result['error']}"
            action_performed = None
        elif action_result and "message" in action_result:
            response_message = action_result["message"]
            action_performed = intent
        else:
            action_performed = intent if intent != "general_response" else None

        return schemas.ChatResponse(
            response=response_message,
            action_performed=action_performed,
            data=action_result.get("data") if action_result else None
        )

    except Exception as e:
        return schemas.ChatResponse(
            response=f"I encountered an error: {str(e)}",
            action_performed=None,
            data=None
        )

def handle_schedule_event(details: dict, db: Session) -> dict:
    try:
        required_fields = ["title", "start_time", "end_time"]
        for field in required_fields:
            if field not in details:
                return {"error": f"Missing required field: {field}"}

        # Debug print to see what we're getting
        print(f"Creating event with details: {details}")

        start_time = datetime.fromisoformat(details["start_time"])
        end_time = datetime.fromisoformat(details["end_time"])

        # Handle multi-day events (e.g., sleep from 10pm to 6am next day)
        if end_time < start_time:
            end_time = end_time + timedelta(days=1)

        event_data = {
            "title": details["title"],
            "start_time": start_time,
            "end_time": end_time,
            "description": details.get("description"),
            "location": details.get("location"),
            "is_recurring": details.get("is_recurring", False),
            "recurrence_rule": details.get("recurrence_rule"),
            "recurrence_end_date": datetime.fromisoformat(details["recurrence_end_date"]) if details.get("recurrence_end_date") else None
        }

        print(f"Event data being saved: {event_data}")

        new_event = models.Event(**event_data)
        db.add(new_event)
        db.commit()
        db.refresh(new_event)

        # Create a better response message based on whether it's recurring
        if new_event.is_recurring:
            recurrence_desc = {
                "daily": "every day",
                "weekly": "every week",
                "weekdays": "every weekday (Monday-Friday)",
                "MWF": "every Monday, Wednesday, and Friday",
                "MW": "every Monday and Wednesday",
                "TT": "every Tuesday and Thursday"
            }
            recur_text = recurrence_desc.get(new_event.recurrence_rule, f"recurring ({new_event.recurrence_rule})")
            message = f"Successfully scheduled '{new_event.title}' {recur_text} from {new_event.start_time.strftime('%H:%M')} to {new_event.end_time.strftime('%H:%M')}"
        else:
            message = f"Successfully scheduled '{new_event.title}' on {new_event.start_time.strftime('%Y-%m-%d')} from {new_event.start_time.strftime('%H:%M')} to {new_event.end_time.strftime('%H:%M')}"

        return {
            "message": message,
            "data": {"event_id": new_event.id, "is_recurring": new_event.is_recurring, "recurrence_rule": new_event.recurrence_rule}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_update_event(details: dict, db: Session) -> dict:
    try:
        event = None
        if "event_id" in details:
            event = db.query(models.Event).filter(models.Event.id == details["event_id"]).first()
        elif "event_title" in details:
            event = db.query(models.Event).filter(models.Event.title == details["event_title"]).first()

        if not event:
            return {"error": "Event not found"}

        updateable_fields = ["title", "start_time", "end_time", "description", "location"]
        for field in updateable_fields:
            if field in details:
                if field in ["start_time", "end_time"]:
                    setattr(event, field, datetime.fromisoformat(details[field]))
                else:
                    setattr(event, field, details[field])

        db.commit()
        db.refresh(event)

        return {"message": f"Successfully updated event '{event.title}'"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_delete_event(details: dict, db: Session) -> dict:
    try:
        event = None
        if "event_id" in details:
            event = db.query(models.Event).filter(models.Event.id == details["event_id"]).first()
        elif "event_title" in details:
            event = db.query(models.Event).filter(models.Event.title == details["event_title"]).first()

        if not event:
            return {"error": "Event not found"}

        event_title = event.title
        db.delete(event)
        db.commit()

        return {"message": f"Successfully deleted event '{event_title}'"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_query_events(details: dict, db: Session) -> dict:
    try:
        query = db.query(models.Event)

        if "start_date" in details:
            start_date = datetime.fromisoformat(details["start_date"])
            query = query.filter(models.Event.start_time >= start_date)

        if "end_date" in details:
            end_date = datetime.fromisoformat(details["end_date"])
            query = query.filter(models.Event.end_time <= end_date)

        events = query.order_by(models.Event.start_time).all()

        if not events:
            return {"message": "No events found for the specified period"}

        events_list = []
        for event in events[:10]:  # Limit to 10 events
            events_list.append(f"{event.title}: {event.start_time.strftime('%Y-%m-%d %H:%M')}")

        return {
            "message": f"Found {len(events)} event(s):\n" + "\n".join(events_list),
            "data": {"event_count": len(events)}
        }
    except Exception as e:
        return {"error": str(e)}

def handle_create_habit(details: dict, db: Session) -> dict:
    try:
        if "title" not in details:
            return {"error": "Habit title is required"}

        existing_habit = db.query(models.Habit).filter(
            models.Habit.title == details["title"],
            models.Habit.is_active == True
        ).first()

        if existing_habit:
            return {"error": f"An active habit '{details['title']}' already exists"}

        new_habit = models.Habit(
            title=details["title"],
            description=details.get("description")
        )
        db.add(new_habit)
        db.commit()
        db.refresh(new_habit)

        return {
            "message": f"Successfully created habit '{new_habit.title}'",
            "data": {"habit_id": new_habit.id}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_complete_habit(details: dict, db: Session) -> dict:
    try:
        habit = None
        if "habit_id" in details:
            habit = db.query(models.Habit).filter(models.Habit.id == details["habit_id"]).first()
        elif "title" in details:
            habit = db.query(models.Habit).filter(
                models.Habit.title.ilike(f"%{details['title']}%"),
                models.Habit.is_active == True
            ).first()

        if not habit:
            return {"error": "Habit not found"}

        completion_date = date.today()
        if "date" in details:
            completion_date = datetime.fromisoformat(details["date"]).date()

        existing_completion = db.query(models.HabitCompletion).filter(
            models.HabitCompletion.habit_id == habit.id,
            models.HabitCompletion.completion_date == completion_date
        ).first()

        if existing_completion:
            return {"message": f"'{habit.title}' is already marked as complete for {completion_date}"}

        new_completion = models.HabitCompletion(
            habit_id=habit.id,
            completion_date=completion_date,
            notes=details.get("notes")
        )
        db.add(new_completion)
        db.commit()

        return {"message": f"Great job! Marked '{habit.title}' as complete for {completion_date}"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_uncomplete_habit(details: dict, db: Session) -> dict:
    try:
        habit = None
        if "habit_id" in details:
            habit = db.query(models.Habit).filter(models.Habit.id == details["habit_id"]).first()
        elif "title" in details:
            habit = db.query(models.Habit).filter(
                models.Habit.title.ilike(f"%{details['title']}%"),
                models.Habit.is_active == True
            ).first()

        if not habit:
            return {"error": "Habit not found"}

        completion_date = date.today()
        if "date" in details:
            completion_date = datetime.fromisoformat(details["date"]).date()

        completion = db.query(models.HabitCompletion).filter(
            models.HabitCompletion.habit_id == habit.id,
            models.HabitCompletion.completion_date == completion_date
        ).first()

        if not completion:
            return {"message": f"'{habit.title}' was not marked as complete for {completion_date}"}

        db.delete(completion)
        db.commit()

        return {"message": f"Unmarked '{habit.title}' as complete for {completion_date}"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_delete_habit(details: dict, db: Session) -> dict:
    try:
        habit = None
        if "habit_id" in details:
            habit = db.query(models.Habit).filter(models.Habit.id == details["habit_id"]).first()
        elif "title" in details:
            habit = db.query(models.Habit).filter(
                models.Habit.title.ilike(f"%{details['title']}%"),
                models.Habit.is_active == True
            ).first()

        if not habit:
            return {"error": "Habit not found"}

        habit.is_active = False
        db.commit()

        return {"message": f"Successfully stopped tracking '{habit.title}'"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_query_habits(details: dict, db: Session) -> dict:
    try:
        check_date = date.today()
        if "date" in details:
            check_date = datetime.fromisoformat(details["date"]).date()

        query = db.query(models.Habit)
        if not details.get("include_inactive", False):
            query = query.filter(models.Habit.is_active == True)

        habits = query.all()

        if not habits:
            return {"message": "No active habits found"}

        habits_status = []
        for habit in habits:
            completion = db.query(models.HabitCompletion).filter(
                models.HabitCompletion.habit_id == habit.id,
                models.HabitCompletion.completion_date == check_date
            ).first()

            status = "✓" if completion else "○"
            habits_status.append(f"{status} {habit.title}")

        return {
            "message": f"Habits for {check_date}:\n" + "\n".join(habits_status),
            "data": {"habit_count": len(habits)}
        }
    except Exception as e:
        return {"error": str(e)}

def handle_modify_instance(details: dict, db: Session) -> dict:
    """Modify a specific instance of a recurring event"""
    try:
        if "event_title" not in details or "specific_date" not in details:
            return {"error": "Event title and specific date are required"}

        # Find the recurring event
        event = db.query(models.Event).filter(
            models.Event.title.ilike(f"%{details['event_title']}%"),
            models.Event.is_recurring == True
        ).first()

        if not event:
            # Try finding non-recurring event on that date
            specific_date = datetime.fromisoformat(details["specific_date"] + "T00:00:00").date()
            event = db.query(models.Event).filter(
                models.Event.title.ilike(f"%{details['event_title']}%"),
                models.Event.start_time >= specific_date,
                models.Event.start_time < specific_date + timedelta(days=1)
            ).first()

        if not event:
            return {"error": f"Event '{details['event_title']}' not found"}

        # Create a new one-time event for the specific date with modified times
        new_event = models.Event(
            title=event.title,
            description=f"Modified instance of {event.title}",
            start_time=datetime.fromisoformat(details["new_start_time"]),
            end_time=datetime.fromisoformat(details["new_end_time"]),
            location=event.location,
            is_recurring=False,
            recurrence_rule=None
        )

        db.add(new_event)
        db.commit()

        return {
            "message": f"Modified {event.title} on {details['specific_date']} to new time",
            "data": {"event_id": new_event.id}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_modify_series(details: dict, db: Session) -> dict:
    """Modify all instances of a recurring event"""
    try:
        if "event_title" not in details:
            return {"error": "Event title is required"}

        events = db.query(models.Event).filter(
            models.Event.title.ilike(f"%{details['event_title']}%")
        ).all()

        if not events:
            return {"error": f"No events found with title '{details['event_title']}'"}

        count = 0
        for event in events:
            if "new_start_time" in details:
                # Extract time from new_start_time and apply to event date
                new_time = datetime.fromisoformat(details["new_start_time"]).time()
                event.start_time = datetime.combine(event.start_time.date(), new_time)

            if "new_end_time" in details:
                new_time = datetime.fromisoformat(details["new_end_time"]).time()
                event.end_time = datetime.combine(event.end_time.date(), new_time)

            count += 1

        db.commit()

        return {
            "message": f"Modified {count} instances of '{details['event_title']}'",
            "data": {"modified_count": count}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_delete_instance(details: dict, db: Session) -> dict:
    """Delete a specific instance of an event"""
    try:
        if "event_title" not in details:
            return {"error": "Event title is required"}

        # If specific date is provided, find event on that date
        if "specific_date" in details:
            specific_date = datetime.fromisoformat(details["specific_date"] + "T00:00:00").date()
            event = db.query(models.Event).filter(
                models.Event.title.ilike(f"%{details['event_title']}%"),
                models.Event.start_time >= specific_date,
                models.Event.start_time < specific_date + timedelta(days=1)
            ).first()
        else:
            # Find next occurrence
            event = db.query(models.Event).filter(
                models.Event.title.ilike(f"%{details['event_title']}%"),
                models.Event.start_time >= datetime.now()
            ).order_by(models.Event.start_time).first()

        if not event:
            return {"error": f"Event '{details['event_title']}' not found"}

        event_title = event.title
        event_date = event.start_time.date()
        db.delete(event)
        db.commit()

        return {"message": f"Deleted '{event_title}' on {event_date}"}
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_detect_conflicts(details: dict, db: Session) -> dict:
    """Detect scheduling conflicts"""
    try:
        start_time = datetime.fromisoformat(details.get("start_time", datetime.now().isoformat()))
        end_time = datetime.fromisoformat(details.get("end_time", (datetime.now() + timedelta(hours=1)).isoformat()))

        # Find overlapping events
        conflicts = db.query(models.Event).filter(
            models.Event.start_time < end_time,
            models.Event.end_time > start_time
        ).all()

        if conflicts:
            conflict_list = [f"{e.title} ({e.start_time.strftime('%H:%M')}-{e.end_time.strftime('%H:%M')})"
                           for e in conflicts]
            return {
                "message": f"Found {len(conflicts)} conflict(s): " + ", ".join(conflict_list),
                "data": {"conflicts": len(conflicts)}
            }
        else:
            return {"message": "No conflicts found for this time slot"}
    except Exception as e:
        return {"error": str(e)}

def handle_bulk_delete(details: dict, db: Session) -> dict:
    """Delete multiple events based on criteria"""
    try:
        query = db.query(models.Event)

        # Filter by keyword
        if "keyword" in details:
            query = query.filter(models.Event.title.ilike(f"%{details['keyword']}%"))

        # Filter by date
        if "filter" in details:
            filter_val = details["filter"].lower()
            if "friday" in filter_val:
                # Find next Friday
                today = datetime.now()
                days_ahead = 4 - today.weekday()  # Friday is 4
                if days_ahead <= 0:
                    days_ahead += 7
                next_friday = today + timedelta(days=days_ahead)
                next_friday_start = next_friday.replace(hour=0, minute=0, second=0)
                next_friday_end = next_friday.replace(hour=23, minute=59, second=59)
                query = query.filter(
                    models.Event.start_time >= next_friday_start,
                    models.Event.start_time <= next_friday_end
                )

        events_to_delete = query.all()

        if not events_to_delete:
            return {"message": "No events found matching the criteria"}

        count = len(events_to_delete)
        for event in events_to_delete:
            db.delete(event)

        db.commit()

        return {
            "message": f"Deleted {count} event(s)",
            "data": {"deleted_count": count}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}

def handle_find_time_slot(details: dict, events_dict: list, claude_service: ClaudeService, db: Session) -> dict:
    try:
        if "duration_hours" not in details or "task_title" not in details:
            return {"error": "Duration and task title are required"}

        duration = float(details["duration_hours"])
        deadline = None
        if "deadline" in details:
            deadline = datetime.fromisoformat(details["deadline"])

        time_slot = claude_service.find_available_time_slot(
            duration,
            events_dict,
            details.get("preferred_times"),
            deadline
        )

        if not time_slot:
            return {"message": "Could not find an available time slot within your constraints"}

        start_time = datetime.fromisoformat(time_slot["start_time"])
        end_time = datetime.fromisoformat(time_slot["end_time"])

        new_event = models.Event(
            title=details["task_title"],
            start_time=start_time,
            end_time=end_time,
            description="Automatically scheduled by Chronos"
        )
        db.add(new_event)
        db.commit()
        db.refresh(new_event)

        return {
            "message": f"Found time for '{details['task_title']}' on {start_time.strftime('%Y-%m-%d')} from {start_time.strftime('%H:%M')} to {end_time.strftime('%H:%M')}",
            "data": {"event_id": new_event.id, "time_slot": time_slot}
        }
    except Exception as e:
        db.rollback()
        return {"error": str(e)}