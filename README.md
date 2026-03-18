# Fullstack Template

FastAPI + PostgreSQL backend, Expo React Native frontend, JWT auth with Google/Apple OAuth.

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Node.js 18+
- Expo CLI (`npm install -g expo-cli`)

### Backend
```bash
cp backend/.env.example backend/.env
# Edit backend/.env with your secrets
docker-compose up --build
# Run migrations (first time)
docker-compose exec backend alembic upgrade head
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npx expo start
```

## Auth Endpoints
- `POST /auth/register` — email/password registration
- `POST /auth/login` — email/password login
- `POST /auth/refresh` — refresh access token
- `POST /auth/logout` — revoke refresh token
- `POST /auth/google` — Google OAuth token exchange
- `POST /auth/apple` — Apple OAuth token exchange
- `GET  /users/me` — current user profile
- `PUT  /users/me` — update profile
