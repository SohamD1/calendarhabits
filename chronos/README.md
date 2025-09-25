# Chronos - Your Intelligent Time Management Assistant

Chronos is a comprehensive web application that combines calendar management, habit tracking, and natural language scheduling through an AI-powered chatbot interface.

## Features

- **Smart Calendar**: Full-featured calendar with month, week, and day views
- **Natural Language Scheduling**: Chat with Claude AI to schedule events using plain English
- **Habit Tracker**: Track daily habits with completion status and progress visualization
- **ICS Export**: Export your calendar to standard ICS format for use with other calendar applications
- **Persistent Storage**: All events and habits are saved to a database

## Tech Stack

- **Backend**: Python FastAPI with SQLAlchemy ORM and SQLite database
- **Frontend**: React with Vite, Chakra UI, and react-big-calendar
- **AI**: Claude API for natural language processing

## Setup Instructions

### Prerequisites

- Python 3.8+
- Node.js 16+
- Claude API key from Anthropic

### Backend Setup

1. Navigate to the backend directory:
```bash
cd chronos/backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create a `.env` file in the backend directory:
```bash
cp .env.example .env
```

5. Add your Claude API key to the `.env` file:
```
ANTHROPIC_API_KEY=your_actual_api_key_here
DATABASE_URL=sqlite:///./chronos.db
```

6. Start the backend server:
```bash
uvicorn app.main:app --reload --port 8000
```

The API will be available at `http://localhost:8000`

### Frontend Setup

1. In a new terminal, navigate to the frontend directory:
```bash
cd chronos/frontend
```

2. Install dependencies:
```bash
npm install
```

3. Start the development server:
```bash
npm run dev
```

The application will be available at `http://localhost:5173`

## Usage

### Chatbot Commands

The chatbot understands various natural language commands:

**Event Management:**
- "Schedule a meeting tomorrow at 3pm"
- "Add gym every Monday and Wednesday at 6am"
- "My project deadline is Friday at 5pm"
- "Find 2 hours for studying this week"

**Habit Management:**
- "Create a habit: Meditate for 10 minutes"
- "I finished my meditation today"
- "Did I complete my reading yesterday?"
- "Stop tracking the water drinking habit"

### Calendar Features

- Click and drag on the calendar to create events
- Click on events to delete them
- Switch between month, week, and day views
- Export all events to ICS format

### Habit Tracker

- Add new habits with optional descriptions
- Check off completed habits for each day
- View completion statistics
- Navigate between different dates to track history

## API Documentation

Once the backend is running, visit `http://localhost:8000/docs` for interactive API documentation.

## Project Structure

```
chronos/
├── backend/
│   ├── app/
│   │   ├── api/          # API endpoints
│   │   ├── models/       # Database models
│   │   ├── services/     # Business logic
│   │   ├── utils/        # Utility functions
│   │   ├── database.py   # Database configuration
│   │   ├── schemas.py    # Pydantic schemas
│   │   └── main.py       # FastAPI application
│   ├── requirements.txt  # Python dependencies
│   └── .env             # Environment variables
│
└── frontend/
    ├── src/
    │   ├── components/   # React components
    │   ├── services/     # API services
    │   ├── App.jsx      # Main application component
    │   └── main.jsx     # Application entry point
    ├── package.json     # Node dependencies
    └── vite.config.js   # Vite configuration
```

## Troubleshooting

- **Database Issues**: Delete `chronos.db` in the backend directory to reset the database
- **API Connection**: Ensure the backend is running on port 8000
- **Claude API Errors**: Verify your API key is correct in the `.env` file

## License

This project is created for demonstration purposes.