# GoComet DAW - Ride Hailing Application

A scalable, multi-tenant ride-hailing platform similar to Uber/Ola, built with FastAPI, PostgreSQL, and Redis.

## Table of Contents
- [Features](#features)
- [Tech Stack](#tech-stack)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [API Documentation](#api-documentation)
- [Running the Application](#running-the-application)
- [Testing](#testing)
- [Monitoring with New Relic](#monitoring-with-new-relic)
- [Frontend Setup](#frontend-setup)
- [Deployment](#deployment)
- [Contributing](#contributing)
- [License](#license)

## Features

- **User Management**
  - User registration and authentication (JWT)
  - Profile management
  - Role-based access control

- **Driver Management**
  - Driver registration and verification
  - Real-time location tracking
  - Driver availability status

- **Ride Management**
  - Real-time ride requests
  - Driver-rider matching
  - Ride status tracking
  - Fare calculation
  - Ride history

- **Payment Processing**
  - Multiple payment methods
  - Transaction history
  - Refund processing

- **Real-time Updates**
  - WebSocket support for real-time notifications
  - Live driver tracking
  - Ride status updates

## Tech Stack

### Backend
- **Framework**: FastAPI (Python 3.9+)
- **Database**: PostgreSQL
- **Cache**: Redis
- **Authentication**: JWT (JSON Web Tokens)
- **API Documentation**: OpenAPI (Swagger UI)
- **Monitoring**: New Relic
- **Testing**: Pytest
- **Containerization**: Docker

### Frontend (Basic)
- HTML5, CSS3, JavaScript
- Map Integration (Leaflet.js)
- WebSocket for real-time updates

## Architecture

### High-Level Architecture
```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│   Web Client    │◄───►│   FastAPI API   │◄───►│   PostgreSQL    │
│  (Frontend)     │     │   (Backend)     │     │   (Database)    │
│                 │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                ▲
                                │
                                ▼
                        ┌─────────────────┐
                        │                 │
                        │      Redis      │
                        │    (Cache &     │
                        │   Pub/Sub)      │
                        │                 │
                        └─────────────────┘
```

### Directory Structure
```
ride-hailing-app/
├── app/                          # Main application package
│   ├── api/                      # API routes
│   │   └── v1/                   # API version 1
│   │       ├── endpoints/        # API endpoint modules
│   │       └── api.py            # API router
│   ├── core/                     # Core functionality
│   │   ├── config.py            # Application configuration
│   │   ├── security.py          # Authentication and security
│   │   └── redis.py             # Redis client
│   ├── db/                      # Database related code
│   │   ├── models/              # SQLAlchemy models
│   │   └── session.py           # Database session management
│   ├── schemas/                 # Pydantic schemas
│   └── services/                # Business logic services
├── tests/                       # Test files
├── alembic/                     # Database migrations
├── frontend/                    # Frontend application
│   ├── static/                  # Static files (CSS, JS, images)
│   └── templates/               # HTML templates
├── .env.example                # Example environment variables
├── alembic.ini                 # Alembic configuration
├── docker-compose.yml          # Docker Compose configuration
├── Dockerfile                  # Backend Dockerfile
├── requirements.txt            # Python dependencies
└── README.md                   # This file
```

## Prerequisites

- Python 3.9+
- PostgreSQL 13+
- Redis 6+
- Node.js 16+ (for frontend development)
- Docker (optional, for containerization)

## Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/ride-hailing-app.git
   cd ride-hailing-app
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

## Configuration

Create a `.env` file in the root directory with the following variables:

```env
# Application
DEBUG=True
SECRET_KEY=your-secret-key

# Database
DATABASE_URL=postgresql://user:password@localhost/ridehailing
TEST_DATABASE_URL=postgresql://user:password@localhost/ridehailing_test

# Redis
REDIS_URL=redis://localhost:6379/0

# JWT
SECRET_KEY=your-jwt-secret
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=1440  # 24 hours

# New Relic
NEW_RELIC_LICENSE_KEY=your-license-key
NEW_RELIC_APP_NAME=ride-hailing-api

# Application Settings
BASE_FARE=2.50
PER_KM_RATE=1.50
```

## API Documentation

Once the application is running, you can access the following documentation:

- **Swagger UI**: http://localhost:8000/api/docs
- **ReDoc**: http://localhost:8000/api/redoc

## Running the Application

1. **Start Redis**
   ```bash
   redis-server
   ```

2. **Set up the database**
   ```bash
   # Run migrations
   alembic upgrade head
   
   # Create initial data (optional)
   python -m app.db.init_db
   ```

3. **Start the application**
   ```bash
   uvicorn app.main:app --reload
   ```

The application will be available at http://localhost:8000

## Testing

Run the test suite with:

```bash
pytest
```

## Monitoring with New Relic

1. Sign up for a New Relic account at https://newrelic.com
2. Install the New Relic agent:
   ```bash
   pip install newrelic
   ```
3. Update your `.env` file with your New Relic license key
4. Run the application with the New Relic agent:
   ```bash
   newrelic-admin run-program uvicorn app.main:app --reload
   ```

## Frontend Setup

1. Navigate to the frontend directory:
   ```bash
   cd frontend
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Start the development server:
   ```bash
   npm start
   ```

The frontend will be available at http://localhost:3000

## Deployment

### Docker Deployment

1. Build the Docker images:
   ```bash
   docker-compose build
   ```

2. Start the services:
   ```bash
   docker-compose up -d
   ```

### Cloud Deployment

For production deployment, consider using:
- **Backend**: AWS ECS, Google Cloud Run, or Azure Container Apps
- **Database**: AWS RDS, Google Cloud SQL, or Azure Database for PostgreSQL
- **Cache**: AWS ElastiCache, Google Memorystore, or Azure Cache for Redis

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## API Endpoints Reference

### Authentication

| Method | Endpoint              | Description                |
|--------|-----------------------|----------------------------|
| POST   | /api/v1/auth/register | Register a new user        |
| POST   | /api/v1/auth/token    | Login and get access token |

### Users

| Method | Endpoint          | Description                |
|--------|-------------------|----------------------------|
| GET    | /api/v1/users/me  | Get current user profile   |
| PUT    | /api/v1/users/me  | Update current user        |
| GET    | /api/v1/users/    | List all users (admin only)|

### Drivers

| Method | Endpoint                     | Description                     |
|--------|------------------------------|---------------------------------|
| POST   | /api/v1/drivers/register     | Register as a driver            |
| PUT    | /api/v1/drivers/me/status    | Update driver status            |
| GET    | /api/v1/drivers/me           | Get current driver profile      |
| GET    | /api/v1/drivers/nearby       | Find nearby available drivers   |

### Rides

| Method | Endpoint              | Description                     |
|--------|-----------------------|---------------------------------|
| POST   | /api/v1/rides/        | Request a new ride              |
| GET    | /api/v1/rides/{id}    | Get ride details                |
| POST   | /api/v1/rides/{id}/accept | Driver accepts a ride request   |
| POST   | /api/v1/rides/{id}/start | Start a ride                   |
| POST   | /api/v1/rides/{id}/complete | Complete a ride               |

### Payments

| Method | Endpoint              | Description                     |
|--------|-----------------------|---------------------------------|
| POST   | /api/v1/payments/     | Process a payment               |
| GET    | /api/v1/payments/{id} | Get payment details             |
| POST   | /api/v1/payments/{id}/refund | Process a refund (admin only) |

## Environment Variables

| Variable                  | Description                                 | Default Value                      |
|---------------------------|---------------------------------------------|------------------------------------|
| `DEBUG`                   | Enable debug mode                           | `True`                             |
| `SECRET_KEY`              | Secret key for JWT tokens                   | -                                  |
| `DATABASE_URL`            | PostgreSQL connection string                | -                                  |
| `REDIS_URL`               | Redis connection string                     | `redis://localhost:6379/0`         |
| `NEW_RELIC_LICENSE_KEY`   | New Relic license key                       | -                                  |
| `NEW_RELIC_APP_NAME`      | New Relic application name                  | `ride-hailing-api`                 |
| `BASE_FARE`               | Base fare for rides                         | `2.50`                             |
| `PER_KM_RATE`             | Rate per kilometer                          | `1.50`                             |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT token expiration time in minutes    | `1440` (24 hours)                  |
