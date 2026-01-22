# WALK OUT 🚶

A fun mobile app for amateur hikers that guides them to walk paths forming special shapes like hearts, stars, roses, and more!

## Features

- **Shape Library**: Choose from preset shapes (heart, star, rose, infinity, cat, butterfly) or generate custom ones
- **AI Shape Generation**: Describe any shape and AI will create it for you
- **Smart Route Matching**: The app finds real walking paths that match your chosen shape
- **Real-time Tracking**: Track your walk with live GPS and see your progress
- **Match Scoring**: See how well your walked path matches the target shape
- **GPS Simulator**: Test the app without leaving your desk (development mode)

## Tech Stack

### Backend (Django)
- Django 4.2 + Django REST Framework
- SQLite (development) / PostgreSQL + PostGIS (production)
- OpenAI API for shape generation and recognition

### Mobile (React Native)
- Expo SDK 54
- React Native with TypeScript
- Expo Router for navigation
- NativeWind (Tailwind CSS for React Native)
- Mapbox (placeholder included, ready for integration)

## Getting Started

### Prerequisites

- Python 3.9+
- Node.js 18+
- npm or yarn

### Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Seed preset shapes
python manage.py seed_shapes

# Start the server
python manage.py runserver
```

The API will be available at `http://localhost:8000/api/`

### Mobile Setup

```bash
cd mobile

# Install dependencies
npm install --legacy-peer-deps

# Start Expo development server
npm start
```

Then:
- Press `w` to open in web browser (for development/testing in Cursor)
- Press `i` for iOS simulator
- Press `a` for Android emulator
- Scan QR code with Expo Go app on your phone

## Testing in Cursor (GPS Simulator)

The app includes a built-in GPS simulator for testing without a real phone:

1. Start the app in web mode (`npm start` then press `w`)
2. Look for the yellow **"🔧 GPS SIM"** button in the top-right corner
3. Click to expand the GPS simulator panel
4. Features:
   - **Manual mode**: Set latitude/longitude manually
   - **Auto-walk mode**: Simulate walking along the route
   - **Random mode**: Simulate wandering around
   - Adjustable walking speed

## API Endpoints

### Shapes
- `GET /api/shapes/` - List all shapes
- `GET /api/shapes/presets/` - Get preset shapes only
- `POST /api/shapes/generate/` - Generate shape from AI prompt
- `POST /api/shapes/recognize/` - Recognize shape from drawn image

### Routes
- `POST /api/routes/` - Create a route matching a shape
- `GET /api/routes/{id}/` - Get route details

### Walks
- `POST /api/walks/` - Start a new walk
- `POST /api/walks/{id}/update_position/` - Update GPS position
- `POST /api/walks/{id}/complete/` - Complete the walk
- `POST /api/walks/{id}/pause/` - Pause the walk
- `POST /api/walks/{id}/resume/` - Resume the walk

## Environment Variables

### Backend (.env)
```
DEBUG=True
SECRET_KEY=your-secret-key
OPENAI_API_KEY=your-openai-api-key
MAPBOX_ACCESS_TOKEN=your-mapbox-token
```

### Mobile
The mobile app reads the Mapbox token from the backend API config endpoint.

## Project Structure

```
WALKOUT/
├── backend/                    # Django backend
│   ├── walkout/               # Django project settings
│   ├── api/                   # REST API views and serializers
│   ├── shapes/                # Shape models and services
│   ├── routes/                # Route generation and path matching
│   ├── users/                 # User management
│   └── requirements.txt
│
├── mobile/                     # React Native Expo app
│   ├── app/                   # Expo Router screens
│   │   ├── (tabs)/           # Tab navigation screens
│   │   ├── shape/            # Shape detail screen
│   │   ├── walking.tsx       # Active walking screen
│   │   └── complete.tsx      # Walk completion screen
│   ├── components/           # Reusable components
│   ├── services/             # API and location services
│   └── types/                # TypeScript types
│
└── README.md
```

## Map API Notes

The current implementation includes a **MapPlaceholder** component that simulates map functionality. To use real maps:

1. Sign up for a [Mapbox account](https://www.mapbox.com/)
2. Get your access token
3. Add it to your backend `.env` file
4. Install `@rnmapbox/maps` in the mobile app
5. Replace `MapPlaceholder` with the real Mapbox component

For China Mainland support:
- Mapbox works internationally
- Consider adding Amap (高德) as a secondary provider for better China road data
- Handle GCJ-02 coordinate system conversion for China

## Contributing

This is a learning project. Feel free to fork and experiment!

## License

MIT
