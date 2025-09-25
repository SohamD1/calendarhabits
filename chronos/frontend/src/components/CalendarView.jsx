import React, { useMemo, useState } from 'react';
import { Calendar, momentLocalizer } from 'react-big-calendar';
import moment from 'moment';
import {
  Box,
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalFooter,
  ModalBody,
  ModalCloseButton,
  Button,
  Input,
  VStack,
  HStack,
  Text,
  useDisclosure
} from '@chakra-ui/react';
import 'react-big-calendar/lib/css/react-big-calendar.css';

const localizer = momentLocalizer(moment);

// Color palette for events
const eventColors = [
  '#FF6B6B', // Red
  '#4ECDC4', // Teal
  '#45B7D1', // Blue
  '#96E6B3', // Green
  '#FFA07A', // Light Coral
  '#DDA0DD', // Plum
  '#F7DC6F', // Yellow
  '#BB8FCE', // Purple
  '#85C1E2', // Sky Blue
  '#F8B739', // Orange
];

// Hash function to consistently assign colors to event titles
const getEventColor = (title) => {
  let hash = 0;
  for (let i = 0; i < title.length; i++) {
    hash = title.charCodeAt(i) + ((hash << 5) - hash);
  }
  return eventColors[Math.abs(hash) % eventColors.length];
};

const CalendarView = ({ events, onEventsChange }) => {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [selectedEvent, setSelectedEvent] = useState(null);
  const [selectedColor, setSelectedColor] = useState('#FF6B6B');
  const [eventColorMap, setEventColorMap] = useState({});

  const calendarEvents = useMemo(() => {
    return events.map(event => {
      // Check if this event title has a custom color
      const customColor = eventColorMap[event.title];
      return {
        id: event.id,
        title: event.title,
        start: new Date(event.start_time),
        end: new Date(event.end_time),
        resource: event,
        color: customColor || getEventColor(event.title),
      };
    });
  }, [events, eventColorMap]);

  const eventStyleGetter = (event, start, end, isSelected) => {
    const style = {
      backgroundColor: event.color || '#3182ce',
      borderRadius: '4px',
      opacity: isSelected ? 1 : 0.85,
      color: 'white',
      border: '1px solid rgba(255,255,255,0.2)',
      display: 'block',
      fontSize: '11px',
      fontWeight: '600',
      padding: '2px 4px',
      textShadow: '0 1px 2px rgba(0,0,0,0.4)',
    };
    return {
      style: style
    };
  };

  const handleSelectSlot = ({ start, end }) => {
    const title = window.prompt('Enter event title:');
    if (title) {
      fetch('/api/events', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          title,
          start_time: start.toISOString(),
          end_time: end.toISOString(),
          description: '',
          is_recurring: false,
        }),
      })
        .then(response => response.json())
        .then(data => {
          onEventsChange();
        })
        .catch(error => console.error('Error creating event:', error));
    }
  };

  const handleSelectEvent = (event) => {
    setSelectedEvent(event);
    setSelectedColor(event.color || getEventColor(event.title));
    onOpen();
  };

  const handleColorChange = () => {
    // Update color for all events with the same title
    setEventColorMap(prev => ({
      ...prev,
      [selectedEvent.title]: selectedColor
    }));
    onClose();
  };

  const handleDeleteEvent = () => {
    if (selectedEvent) {
      const confirmDelete = window.confirm(`Delete "${selectedEvent.title}"?`);
      if (confirmDelete) {
        fetch(`/api/events/${selectedEvent.id}`, {
          method: 'DELETE',
        })
          .then(() => {
            onEventsChange();
            onClose();
          })
          .catch(error => console.error('Error deleting event:', error));
      }
    }
  };

  return (
    <Box height="100%" bg="#000" borderRadius="md" p={2}>
      <style>
        {`
          .rbc-calendar {
            height: 100%;
            background-color: #000;
            color: #fff;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', sans-serif;
          }
          .rbc-header {
            padding: 10px 3px;
            font-weight: 600;
            color: #fff;
            background: #111;
            border-bottom: 1px solid #333;
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 1px;
          }
          .rbc-header + .rbc-header {
            border-left: 1px solid #333;
          }
          .rbc-today {
            background-color: #1a1a1a !important;
          }
          .rbc-off-range-bg {
            background-color: #0a0a0a;
          }
          .rbc-day-bg {
            border-left: 1px solid #222;
            background-color: #000;
          }
          .rbc-month-row {
            border-top: 1px solid #222;
          }
          .rbc-date-cell {
            padding: 4px;
            text-align: right;
          }
          .rbc-date-cell > a {
            color: #fff !important;
          }
          .rbc-now .rbc-button-link {
            font-weight: bold;
            color: #fff;
          }
          .rbc-toolbar {
            margin-bottom: 15px;
            padding: 10px;
            background: #111;
            border: 1px solid #333;
            border-radius: 8px;
          }
          .rbc-toolbar button {
            color: #fff;
            border: 1px solid #fff;
            background-color: transparent;
            padding: 8px 16px;
            border-radius: 4px;
            transition: all 0.2s;
            font-weight: 500;
            text-transform: uppercase;
            font-size: 11px;
            letter-spacing: 0.5px;
          }
          .rbc-toolbar button:hover {
            background-color: #fff;
            color: #000;
          }
          .rbc-toolbar button.rbc-active {
            background-color: #fff;
            color: #000;
            border-color: #fff;
          }
          .rbc-toolbar button:focus {
            outline: none;
            box-shadow: 0 0 0 2px rgba(255,255,255,0.3);
          }
          .rbc-toolbar-label {
            font-weight: 700;
            font-size: 18px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: #fff;
          }
          .rbc-month-view {
            border: 1px solid #333;
            border-radius: 8px;
            overflow: hidden;
          }
          .rbc-event {
            padding: 2px 4px;
            font-size: 11px;
            font-weight: 600;
            box-shadow: 0 1px 3px rgba(0,0,0,0.5);
            cursor: pointer;
          }
          .rbc-event:hover {
            box-shadow: 0 2px 6px rgba(0,0,0,0.7);
            transform: translateY(-1px);
          }
          .rbc-selected {
            box-shadow: 0 3px 8px rgba(255,255,255,0.3) !important;
          }
          .rbc-btn-group button + button {
            margin-left: 8px;
          }
          .rbc-time-slot {
            border-top: 1px solid #222;
            color: #aaa;
          }
          .rbc-time-content {
            border-top: 1px solid #333;
          }
          .rbc-time-header-cell {
            color: #fff;
            background: #111;
          }
          .rbc-timeslot-group {
            border-bottom: 1px solid #222;
          }
          .rbc-current-time-indicator {
            background-color: #ff4444;
          }
          .rbc-label {
            color: #aaa;
          }
          .rbc-day-slot .rbc-time-slot {
            border-top: 1px solid #222;
          }
          .rbc-slot-selection {
            background-color: rgba(255,255,255,0.1);
          }
          .rbc-slot-selecting {
            background-color: rgba(255,255,255,0.2);
          }
          .rbc-agenda-view {
            color: #fff;
          }
          .rbc-agenda-view table.rbc-agenda-table {
            border: 1px solid #333;
          }
          .rbc-agenda-view table.rbc-agenda-table tbody > tr > td {
            color: #fff;
            border-bottom: 1px solid #222;
          }
          .rbc-agenda-view table.rbc-agenda-table .rbc-agenda-time-cell {
            color: #aaa;
          }
          .rbc-agenda-view table.rbc-agenda-table thead > tr > th {
            color: #fff;
            border-bottom: 1px solid #333;
          }
        `}
      </style>
      <Calendar
        localizer={localizer}
        events={calendarEvents}
        startAccessor="start"
        endAccessor="end"
        style={{ height: '100%' }}
        onSelectSlot={handleSelectSlot}
        onSelectEvent={handleSelectEvent}
        selectable
        popup
        eventPropGetter={eventStyleGetter}
        views={['month', 'week', 'day', 'agenda']}
        defaultView="month"
      />

      <Modal isOpen={isOpen} onClose={onClose}>
        <ModalOverlay />
        <ModalContent bg="#111" color="white" border="1px solid #333">
          <ModalHeader borderBottom="1px solid #333">
            Event Options: {selectedEvent?.title}
          </ModalHeader>
          <ModalCloseButton />
          <ModalBody>
            <VStack spacing={4} align="stretch">
              <Box>
                <Text mb={2}>Choose Color:</Text>
                <HStack spacing={2} flexWrap="wrap">
                  {eventColors.map(color => (
                    <Box
                      key={color}
                      w="40px"
                      h="40px"
                      bg={color}
                      borderRadius="md"
                      cursor="pointer"
                      border={selectedColor === color ? "3px solid white" : "1px solid #333"}
                      onClick={() => setSelectedColor(color)}
                    />
                  ))}
                </HStack>
              </Box>
              <Box>
                <Text mb={2}>Custom Color:</Text>
                <Input
                  type="color"
                  value={selectedColor}
                  onChange={(e) => setSelectedColor(e.target.value)}
                  h="50px"
                  cursor="pointer"
                />
              </Box>
              {selectedEvent?.resource?.is_recurring && (
                <Text fontSize="sm" color="gray.400">
                  This color will apply to all "{selectedEvent.title}" events
                </Text>
              )}
            </VStack>
          </ModalBody>
          <ModalFooter borderTop="1px solid #333">
            <Button
              colorScheme="red"
              variant="outline"
              mr={3}
              onClick={handleDeleteEvent}
            >
              Delete Event
            </Button>
            <Button
              variant="outline"
              mr={3}
              onClick={onClose}
              color="white"
              borderColor="white"
              _hover={{ bg: 'white', color: 'black' }}
            >
              Cancel
            </Button>
            <Button
              bg="white"
              color="black"
              _hover={{ bg: 'gray.200' }}
              onClick={handleColorChange}
            >
              Apply Color
            </Button>
          </ModalFooter>
        </ModalContent>
      </Modal>
    </Box>
  );
};

export default CalendarView;