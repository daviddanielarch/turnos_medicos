# Turnos Médicos - Medical Appointment System

The main driver behind this system is the fact that sometimes we need to wait for a couple of months in order to get an appointment with our favorite doctor. Since waiting sucks, and it is pretty common for people to cancel their appointments, this system was designed with the idea to be able to get appointments sooner by grabbing appointments cancelled by other patients.

## 🏥 Project Overview

This system helps patients find and manage medical appointments at Sanatorio Allende in Córdoba, Argentina. It includes:

- **Automated Appointment Finder**: Polls Allende's patient portal API for freed-up appointment slots
- **Django Backend API**: RESTful API with Auth0 authentication
- **ntfy Notifications**: Appointment updates published to each patient's [ntfy.sh](https://ntfy.sh) topic, with a button to book the appointment

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     ntfy.sh     │◄───│  Django Backend │◄──►│  Allende Portal │
│ (notifications) │    │     (API)       │    │      (API)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                 │
                                 ▼
                       ┌─────────────────┐
                       │  PostgreSQL DB  │
                       └─────────────────┘
```

## 🚀 Features

### Core Functionality

- **Automated Appointment Monitoring**: Continuously checks for better appointment slots
- **Real-time Notifications**: ntfy.sh notifications for appointment updates
- **User Authentication**: Secure Auth0-based authentication
- **Patient Management**: Multiple patient profiles per user

### Backend Features

- **RESTful API**: Comprehensive API for all operations
- **Database Management**: PostgreSQL with Django ORM
- **Authentication**: JWT-based Auth0 integration
- **CORS Support**: Cross-origin resource sharing
- **Admin Interface**: Django admin for data management

## 📋 Prerequisites

### System Requirements

- **Python 3.8+**
- **PostgreSQL 15+**
- **Docker & Docker Compose**

### External Services

- **Auth0 Account** (for authentication)

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd turnos_medicos
```

### 2. Backend Setup

#### Install Python Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Database Setup

```bash
# Start PostgreSQL with Docker
docker-compose up -d postgres

# Run migrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser
```

#### Environment Configuration

Create a `.env` file in the root directory:

```bash
# Database
PGDATABASE=liftoff
PGUSER=unicodeveloper
PGPASSWORD=your_password
PGHOST=localhost
PGPORT=5432

# Auth0 Configuration
AUTH0_DOMAIN=your-tenant.auth0.com
AUTH0_CLIENT_ID=your-auth0-client-id
AUTH0_AUDIENCE=https://your-api-identifier

# CORS Configuration
CORS_ALLOW_ALL_ORIGINS=True
```

## 🚀 Running the Application

### Backend Development Server

```bash
# Start the Django development server
python manage.py runserver

# The API will be available at http://localhost:8000
```

## 🧪 Testing

### Backend Tests

```bash
# Run all tests
make test
```

### Code Quality

```bash
# Format code
make format

# Run pre-commit hooks
make precommit-run

# Setup pre-commit (first time)
make precommit-setup
```

## 🐳 Docker

### Development

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

## 📈 Monitoring & Logging

- **Sentry Integration**: Error tracking and monitoring
- **Logging**: Comprehensive logging throughout the application

## 🚀 Deployments

- **Automated deployments** Deployments are performed automatically on merge to main.
- **Simple Infrastructure** Code runs on Railway (backend and appointment finder cron)
