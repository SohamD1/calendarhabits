import os
import json
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta, date
from anthropic import Anthropic
from dotenv import load_dotenv
import re
import time

load_dotenv()

class ClaudeService:
    def __init__(self):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found in environment variables")
        self.client = Anthropic(api_key=api_key, max_retries=2)

    def process_chat_message(self, message: str, existing_events: List[Dict] = None) -> Dict[str, Any]:
        system_prompt = """You are Chronos, an advanced AI scheduling assistant. You help users manage their time intelligently.

        CAPABILITIES:
        1. Schedule events (one-time and recurring)
        2. Modify specific instances of recurring events
        3. Detect and resolve scheduling conflicts
        4. Find optimal times for tasks
        5. Create and manage habits
        6. Query and search events
        7. Bulk operations
        8. Smart suggestions based on patterns

        UNDERSTANDING TIME:
        - "next Monday" = upcoming Monday
        - "this Thursday" = Thursday of current week
        - "tomorrow morning" = tomorrow 9am
        - "evening" = 6pm-9pm range
        - "lunch" = 12pm-1pm
        - "end of day" = 5pm-6pm
        - Specific dates like "25th" or "Dec 25" or "Thursday 25th"

        RESPONSE FORMAT (MUST be valid JSON):
        {
            "intent": "string",
            "details": {},
            "message": "string"
        }

        INTENTS:
        - schedule_event: Create new event
        - modify_instance: Modify single occurrence of recurring event
        - modify_series: Modify all occurrences
        - delete_instance: Delete single occurrence
        - delete_series: Delete all occurrences
        - query_events: Search/list events
        - detect_conflicts: Check for conflicts
        - find_time_slot: Find available time
        - bulk_schedule: Multiple events at once
        - create_habit: Create habit
        - complete_habit: Mark habit done
        - general_response: General chat

        EXAMPLES:

        User: "Change leetcode on Thursday 25th to 5-6pm"
        Response: {
            "intent": "modify_instance",
            "details": {
                "event_title": "leetcode",
                "specific_date": "2025-09-25",
                "new_start_time": "2025-09-25T17:00:00",
                "new_end_time": "2025-09-25T18:00:00"
            },
            "message": "I'll change the leetcode session on Thursday, September 25th to 5-6pm"
        }

        User: "Add coffee chat at 4:30-5pm"
        Response: {
            "intent": "schedule_event",
            "details": {
                "title": "coffee chat",
                "start_time": "2025-09-22T16:30:00",
                "end_time": "2025-09-22T17:00:00",
                "is_recurring": false
            },
            "message": "Added coffee chat today at 4:30-5pm"
        }

        User: "What's my schedule tomorrow?"
        Response: {
            "intent": "query_events",
            "details": {
                "date_range": "tomorrow"
            },
            "message": "Let me show you tomorrow's schedule"
        }

        User: "Find 2 hours for project work this week"
        Response: {
            "intent": "find_time_slot",
            "details": {
                "duration_hours": 2,
                "task_title": "project work",
                "deadline": "end_of_week"
            },
            "message": "I'll find 2 hours for project work this week"
        }

        User: "Cancel all meetings on Friday"
        Response: {
            "intent": "bulk_delete",
            "details": {
                "filter": "friday",
                "keyword": "meeting"
            },
            "message": "I'll cancel all meetings on Friday"
        }

        User: "Move tomorrow's gym to 7am"
        Response: {
            "intent": "modify_instance",
            "details": {
                "event_title": "gym",
                "specific_date": "2025-09-23",
                "new_start_time": "2025-09-23T07:00:00",
                "new_end_time": "2025-09-23T08:15:00"
            },
            "message": "I'll move tomorrow's gym session to 7am"
        }

        SMART PATTERNS:
        - If user mentions specific date for recurring event, use modify_instance
        - If user says "all" or "every", use modify_series
        - Detect conflicts and suggest alternatives
        - Parse relative dates correctly
        - Understand context from previous messages

        Today's date: """ + datetime.now().strftime("%Y-%m-%d (%A)")

        # Add context about existing events
        context = ""
        if existing_events:
            upcoming = [e for e in existing_events if datetime.fromisoformat(e['start_time']) > datetime.now()][:5]
            if upcoming:
                context = "\nUpcoming events:\n"
                for e in upcoming:
                    start = datetime.fromisoformat(e['start_time'])
                    context += f"- {e['title']}: {start.strftime('%b %d %H:%M')}\n"

        # Try API call with retry logic
        max_retries = 3
        retry_delay = 1

        for attempt in range(max_retries):
            try:
                response = self.client.messages.create(
                    model="claude-3-5-sonnet-20241022",
                    max_tokens=1000,
                    temperature=0.3,
                    system=system_prompt,
                    messages=[
                        {"role": "user", "content": f"{context}\n\nUser message: {message}"}
                    ]
                )

                response_text = response.content[0].text.strip()
                break  # Success, exit retry loop

            except Exception as api_error:
                print(f"API attempt {attempt + 1} failed: {api_error}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    # All retries failed, use fallback
                    print(f"All API attempts failed, using fallback parser")
                    return self._fallback_parse(message, existing_events)

        # Clean up response
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

        try:
            parsed_response = json.loads(response_text)

            # Post-process the response for better handling
            intent = parsed_response.get("intent", "general_response")
            details = parsed_response.get("details", {})

            # Enhanced parsing for complex requests
            if intent == "schedule_event":
                details = self._enhance_schedule_details(message, details)
            elif intent == "modify_instance":
                details = self._enhance_modify_details(message, details, existing_events)

            parsed_response["details"] = details
            return parsed_response

        except json.JSONDecodeError as e:
            print(f"Failed to parse Claude response: {response_text}")
            return self._fallback_parse(message, existing_events)

    def _enhance_schedule_details(self, message: str, details: Dict) -> Dict:
        """Enhance scheduling details with better time parsing"""
        message_lower = message.lower()

        # Better recurring event detection
        if any(phrase in message_lower for phrase in [
            "every day", "daily", "each day",
            "every weekday", "weekdays", "monday to friday", "mon-fri", "monday through friday",
            "every week", "weekly", "each week",
            "every monday", "every tuesday", "every wednesday", "every thursday", "every friday",
            "mwf", "tts", "monday wednesday friday"
        ]):
            details["is_recurring"] = True

            # Determine recurrence rule
            if any(p in message_lower for p in ["weekday", "monday to friday", "mon-fri", "monday through friday"]):
                details["recurrence_rule"] = "weekdays"
            elif "daily" in message_lower or "every day" in message_lower:
                details["recurrence_rule"] = "daily"
            elif "weekly" in message_lower or "every week" in message_lower:
                details["recurrence_rule"] = "weekly"
            elif "mwf" in message_lower:
                details["recurrence_rule"] = "MWF"

        # Parse time expressions
        details = self._parse_time_expressions(message, details)

        return details

    def _enhance_modify_details(self, message: str, details: Dict, existing_events: List[Dict]) -> Dict:
        """Enhance modification details with date parsing"""
        message_lower = message.lower()

        # Parse specific dates
        date_patterns = [
            (r"(\d{1,2})(st|nd|rd|th)", "day"),  # 25th, 1st, etc.
            (r"(monday|tuesday|wednesday|thursday|friday|saturday|sunday) (\d{1,2})(st|nd|rd|th)?", "weekday_date"),
            (r"tomorrow", "tomorrow"),
            (r"today", "today"),
            (r"next (monday|tuesday|wednesday|thursday|friday|saturday|sunday)", "next_weekday")
        ]

        for pattern, pattern_type in date_patterns:
            match = re.search(pattern, message_lower)
            if match:
                if pattern_type == "day":
                    day = int(match.group(1))
                    # Find the next occurrence of this day
                    target_date = self._find_next_date_with_day(day)
                    details["specific_date"] = target_date.strftime("%Y-%m-%d")
                elif pattern_type == "tomorrow":
                    details["specific_date"] = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
                elif pattern_type == "today":
                    details["specific_date"] = datetime.now().strftime("%Y-%m-%d")
                break

        return details

    def _parse_time_expressions(self, message: str, details: Dict) -> Dict:
        """Parse natural language time expressions"""
        message_lower = message.lower()

        # Time mappings
        time_expressions = {
            "morning": ("09:00", "10:00"),
            "afternoon": ("14:00", "15:00"),
            "evening": ("18:00", "19:00"),
            "lunch": ("12:00", "13:00"),
            "breakfast": ("08:00", "09:00"),
            "dinner": ("19:00", "20:00"),
            "end of day": ("17:00", "18:00"),
            "start of day": ("09:00", "10:00")
        }

        for expr, (start, end) in time_expressions.items():
            if expr in message_lower and "start_time" in details:
                # Update time portion only
                date_part = details["start_time"].split("T")[0]
                details["start_time"] = f"{date_part}T{start}:00"
                details["end_time"] = f"{date_part}T{end}:00"
                break

        return details

    def _find_next_date_with_day(self, day: int) -> datetime:
        """Find the next date with the given day of month"""
        now = datetime.now()
        current_month = now.month
        current_year = now.year

        # Try current month
        try:
            target = datetime(current_year, current_month, day)
            if target >= now:
                return target
        except ValueError:
            pass

        # Try next month
        next_month = current_month + 1 if current_month < 12 else 1
        next_year = current_year if current_month < 12 else current_year + 1

        try:
            return datetime(next_year, next_month, day)
        except ValueError:
            # Day doesn't exist in next month (e.g., Feb 30)
            return now + timedelta(days=30)

    def _fallback_parse(self, message: str, existing_events: List[Dict]) -> Dict[str, Any]:
        """Fallback parser when Claude fails"""
        message_lower = message.lower()

        # Try to detect intent from keywords
        if any(word in message_lower for word in ["schedule", "add", "create", "book"]):
            return {
                "intent": "schedule_event",
                "details": self._extract_event_details(message),
                "message": "I'll help you schedule that event"
            }
        elif any(word in message_lower for word in ["change", "modify", "move", "reschedule"]):
            return {
                "intent": "modify_instance",
                "details": self._extract_modify_details(message),
                "message": "I'll help you modify that event"
            }
        elif any(word in message_lower for word in ["delete", "cancel", "remove"]):
            return {
                "intent": "delete_instance",
                "details": {"event_title": self._extract_event_title(message)},
                "message": "I'll help you remove that event"
            }
        elif any(word in message_lower for word in ["what", "show", "list", "my schedule"]):
            return {
                "intent": "query_events",
                "details": {"date_range": "today"},
                "message": "Let me show you your schedule"
            }
        else:
            return {
                "intent": "general_response",
                "details": {},
                "message": "I understand you want to manage your schedule. Could you be more specific?"
            }

    def _extract_event_details(self, message: str) -> Dict:
        """Extract event details from message"""
        details = {}
        message_lower = message.lower()

        # Determine the date
        target_date = datetime.now()
        weekdays = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
            'friday': 4, 'saturday': 5, 'sunday': 6
        }

        for day_name, day_num in weekdays.items():
            if day_name in message_lower:
                # Find next occurrence of this weekday
                days_ahead = day_num - target_date.weekday()
                if days_ahead <= 0:  # Target day already passed this week
                    days_ahead += 7
                target_date = target_date + timedelta(days=days_ahead)
                break

        # Extract time with improved pattern matching
        time_pattern = r'(\d{1,2}):(\d{2})\s*(am|pm)?\s*(?:to|-)?\s*(\d{1,2}):(\d{2})\s*(am|pm)?'
        match = re.search(time_pattern, message_lower)

        if match:
            # Extract start time
            start_hour = int(match.group(1))
            start_min = int(match.group(2))
            start_ampm = match.group(3)

            # Extract end time
            end_hour = int(match.group(4))
            end_min = int(match.group(5))
            end_ampm = match.group(6)

            # Convert to 24-hour format
            if start_ampm == 'pm' and start_hour != 12:
                start_hour += 12
            elif start_ampm == 'am' and start_hour == 12:
                start_hour = 0

            if end_ampm == 'pm' and end_hour != 12:
                end_hour += 12
            elif end_ampm == 'am' and end_hour == 12:
                end_hour = 0

            # If no am/pm specified, assume pm for afternoon hours
            if not start_ampm and not end_ampm:
                if 1 <= start_hour <= 6:
                    start_hour += 12
                if 1 <= end_hour <= 6:
                    end_hour += 12

            details["start_time"] = f"{target_date.strftime('%Y-%m-%d')}T{start_hour:02d}:{start_min:02d}:00"
            details["end_time"] = f"{target_date.strftime('%Y-%m-%d')}T{end_hour:02d}:{end_min:02d}:00"
        else:
            # Fallback to simpler time extraction
            simple_time = re.search(r'(\d{1,2}):?(\d{2})?\s*(am|pm)?', message_lower)
            if simple_time:
                start_hour = int(simple_time.group(1))
                start_min = simple_time.group(2) if simple_time.group(2) else "00"
                if simple_time.group(3) == "pm" and start_hour != 12:
                    start_hour += 12
                elif not simple_time.group(3) and 1 <= start_hour <= 6:
                    start_hour += 12

                details["start_time"] = f"{target_date.strftime('%Y-%m-%d')}T{start_hour:02d}:{start_min}:00"
                details["end_time"] = (datetime.fromisoformat(details["start_time"]) + timedelta(hours=1)).isoformat()

        # Extract title - look for the main subject/noun in the message
        words = message.split()
        skip_words = ["add", "event", "schedule", "create", "at", "from", "to", "on", "for",
                      "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
                      "tomorrow", "today", "hour", "hours", "minute", "minutes", "one", "two", "three"]
        title_words = []

        # Look for the main subject (usually after action verb)
        for i, word in enumerate(words):
            # Skip time patterns and common words
            if not re.match(r'\d+:?\d*\s*(am|pm)?', word.lower()) and word.lower() not in skip_words:
                # Check if this might be the main subject
                if i > 0 and words[i-1].lower() in ["schedule", "add", "create", "book"]:
                    title_words.append(word)
                    # Get additional context if available
                    if i+1 < len(words) and words[i+1].lower() not in skip_words and not re.match(r'\d+:?\d*', words[i+1]):
                        title_words.append(words[i+1])
                    break
                elif word.lower() in ["meeting", "appointment", "interview", "call", "session", "class", "lesson"]:
                    title_words.append(word)
                    break

        # Fallback: if no title found, look for any meaningful word
        if not title_words:
            for word in words:
                if not re.match(r'\d+:?\d*\s*(am|pm)?', word.lower()) and word.lower() not in skip_words:
                    title_words.append(word)
                    break

        details["title"] = " ".join(title_words) if title_words else "New Event"
        details["is_recurring"] = False

        return details

    def _extract_modify_details(self, message: str) -> Dict:
        """Extract modification details from message"""
        return self._extract_event_details(message)

    def _extract_event_title(self, message: str) -> str:
        """Extract event title from message"""
        # Remove action words and extract the title
        words = message.split()
        title_words = []
        for word in words:
            if word.lower() not in ["delete", "cancel", "remove", "the", "my", "all"]:
                title_words.append(word)
        return " ".join(title_words) if title_words else ""

    def find_available_time_slot(self, duration_hours: float, existing_events: List[Dict],
                                 preferred_times: str = None, deadline: datetime = None) -> Optional[Dict[str, Any]]:
        """Find available time slots intelligently"""
        if not deadline:
            deadline = datetime.now() + timedelta(days=7)

        busy_times = []
        for event in existing_events:
            start = datetime.fromisoformat(event['start_time'])
            end = datetime.fromisoformat(event['end_time'])
            busy_times.append((start, end))

        busy_times.sort(key=lambda x: x[0])

        # Smarter working hours based on existing patterns
        working_hours = self._analyze_working_patterns(existing_events)
        if not working_hours:
            working_hours = {
                'morning': (9, 12),
                'afternoon': (13, 17),
                'evening': (17, 20)
            }

        if preferred_times:
            preference = working_hours.get(preferred_times, (9, 20))
        else:
            preference = (9, 20)

        # Find gaps in schedule
        available_slots = []
        current_time = max(datetime.now(), datetime.now().replace(hour=preference[0], minute=0, second=0))

        for i in range(len(busy_times)):
            if i == 0 and current_time < busy_times[0][0]:
                gap_start = current_time
                gap_end = busy_times[0][0]
            elif i > 0:
                gap_start = busy_times[i-1][1]
                gap_end = busy_times[i][0]
            else:
                continue

            if gap_end - gap_start >= timedelta(hours=duration_hours):
                available_slots.append({
                    "start_time": gap_start.isoformat(),
                    "end_time": (gap_start + timedelta(hours=duration_hours)).isoformat(),
                    "gap_duration": (gap_end - gap_start).total_seconds() / 3600
                })

        # Sort by best fit (prefer slots that match duration closely)
        available_slots.sort(key=lambda x: abs(x["gap_duration"] - duration_hours))

        return available_slots[0] if available_slots else None

    def _analyze_working_patterns(self, events: List[Dict]) -> Dict:
        """Analyze user's working patterns from existing events"""
        if not events:
            return {}

        morning_events = []
        afternoon_events = []
        evening_events = []

        for event in events:
            start = datetime.fromisoformat(event['start_time'])
            hour = start.hour

            if 6 <= hour < 12:
                morning_events.append(hour)
            elif 12 <= hour < 17:
                afternoon_events.append(hour)
            elif 17 <= hour < 22:
                evening_events.append(hour)

        patterns = {}
        if morning_events:
            patterns['morning'] = (min(morning_events), max(morning_events) + 1)
        if afternoon_events:
            patterns['afternoon'] = (min(afternoon_events), max(afternoon_events) + 1)
        if evening_events:
            patterns['evening'] = (min(evening_events), max(evening_events) + 1)

        return patterns