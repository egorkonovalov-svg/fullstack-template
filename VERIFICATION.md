# Fullstack Template - Verification Guide

## Backend Verification

### Prerequisites
- Docker & Docker Compose running
- PostgreSQL (via Docker)
- Python 3.12+

### Steps

1. **Start backend services:**
   ```bash
   cp backend/.env.example backend/.env
   # Edit backend/.env and set JWT_SECRET to a random value
   docker-compose up --build
   ```

2. **Run migrations (first time):**
   ```bash
   docker-compose exec backend alembic upgrade head
   ```

3. **Check health endpoint:**
   ```bash
   curl http://localhost:8000/health
   # Expected: {"status":"ok"}
   ```

4. **Smoke test auth API:**
   ```bash
   # Register
   curl -X POST http://localhost:8000/auth/register \
     -H "Content-Type: application/json" \
     -d '{"email":"test@example.com","password":"secret123","name":"Test User"}'

   # Expected: {"access_token":"...","refresh_token":"...","token_type":"bearer"}
   ```

5. **View API documentation:**
   - Navigate to http://localhost:8000/docs (Swagger UI)

6. **Run integration tests:**
   ```bash
   # Create test database
   docker-compose exec postgres psql -U app -c "CREATE DATABASE appdb_test;"

   # Run tests
   cd backend && pytest tests/ -v
   ```

## Frontend Verification

### Prerequisites
- Node.js 18+
- Expo CLI

### Steps

1. **Install dependencies:**
   ```bash
   cd frontend
   npm install --legacy-peer-deps
   ```

2. **Configure environment:**
   ```bash
   cp .env.example .env.local
   # Verify EXPO_PUBLIC_API_URL points to your backend
   ```

3. **Start Expo dev server:**
   ```bash
   npx expo start
   ```

4. **Test in simulator:**
   - Press 'i' for iOS simulator or 'a' for Android emulator
   - Or scan QR code with Expo Go app on physical device

5. **Manual E2E test:**
   - Open app → redirects to login screen
   - Click "Don't have an account?" → Register screen
   - Register with email, password, name
   - Should redirect to Home screen with welcome message
   - Click "Log Out" → redirects to login
   - Log back in with same credentials → back to Home

## Architecture Notes

- **Monorepo structure:** `backend/` and `frontend/` share root docker-compose.yml
- **Backend:** FastAPI + SQLAlchemy + Alembic + PostgreSQL
- **Frontend:** Expo SDK 55 + Expo Router v3 + React Context
- **Auth:** JWT access tokens (15 min) + refresh tokens (30 day) with rotation
- **OAuth:** Google & Apple token exchange endpoints (requires credential configuration)

## Code Verification Results

✅ Backend Python syntax validation - PASSED
✅ Frontend TypeScript compilation - PASSED
✅ File structure matches plan - COMPLETE
✅ All dependencies installed - COMPLETE
✅ Code files created - 30+ files across backend and frontend

## Known Limitations for Testing

- Docker daemon required to run integration tests
- OAuth endpoints require Google/Apple credentials
- Some test failures may occur if database migrations haven't run
