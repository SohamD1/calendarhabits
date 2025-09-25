from icalendar import Calendar, Event as ICalEvent
from datetime import datetime
from typing import List

def generate_ics(events: List) -> bytes:
    cal = Calendar()
    cal.add('prodid', '-//Chronos Calendar//chronos.app//')
    cal.add('version', '2.0')
    cal.add('calscale', 'GREGORIAN')
    cal.add('method', 'PUBLISH')
    cal.add('x-wr-calname', 'Chronos Calendar')
    cal.add('x-wr-timezone', 'UTC')

    for event in events:
        ical_event = ICalEvent()
        ical_event.add('summary', event.title)
        ical_event.add('dtstart', event.start_time)
        ical_event.add('dtend', event.end_time)
        ical_event.add('dtstamp', datetime.utcnow())
        ical_event.add('uid', f'{event.id}@chronos.app')

        if event.description:
            ical_event.add('description', event.description)

        if event.location:
            ical_event.add('location', event.location)

        if event.is_recurring and event.recurrence_rule:
            rrule = convert_to_rrule(event.recurrence_rule, event.recurrence_end_date)
            if rrule:
                ical_event.add('rrule', rrule)

        cal.add_component(ical_event)

    return cal.to_ical()

def convert_to_rrule(rule: str, end_date: datetime = None) -> dict:
    rrule_dict = {}

    if rule == "daily":
        rrule_dict['freq'] = 'DAILY'
    elif rule == "weekly":
        rrule_dict['freq'] = 'WEEKLY'
    elif rule == "MWF":
        rrule_dict['freq'] = 'WEEKLY'
        rrule_dict['byday'] = ['MO', 'WE', 'FR']
    elif rule == "MW":
        rrule_dict['freq'] = 'WEEKLY'
        rrule_dict['byday'] = ['MO', 'WE']
    elif rule == "TT":
        rrule_dict['freq'] = 'WEEKLY'
        rrule_dict['byday'] = ['TU', 'TH']
    elif rule == "weekdays":
        rrule_dict['freq'] = 'WEEKLY'
        rrule_dict['byday'] = ['MO', 'TU', 'WE', 'TH', 'FR']
    else:
        return None

    if end_date:
        rrule_dict['until'] = end_date

    return rrule_dict