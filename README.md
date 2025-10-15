# Authentication Project

A robust authentication system built with FastAPI, featuring user registration, login, and role-based access control.

## Features

- 🔐 **User Registration** - Secure user registration with email validation
- 🔑 **User Login** - Password-based authentication with bcrypt hashing
- 👥 **Role-Based Access** - Support for user and admin roles
- 🛡️ **Password Security** - Argon2 password hashing for state-of-the-art secure storage
- 📧 **Email Validation** - Built-in email format validation
- 🗄️ **Database Integration** - SQLAlchemy ORM with MySQL support
- ⚡ **Fast API** - High-performance API with automatic documentation

## Tech Stack

- **Framework**: FastAPI
- **Database ORM**: SQLAlchemy
- **Password Hashing**: Passlib with Argon2 (recommended) and Bcrypt
- **Validation**: Pydantic
- **Database**: MySQL (via PyMySQL)
- **Environment Management**: python-dotenv
- **Server**: Uvicorn

## Project Structure

```
Authentication/
├── app/
│   ├── __init__.py
│   ├── main.py           # FastAPI application entry point
│   ├── auth.py           # Password hashing and verification
│   ├── database.py       # Database configuration and session
│   ├── models.py         # SQLAlchemy database models
│   ├── schemas.py        # Pydantic schemas for validation
│   └── routes/
│       └── users.py      # User registration and login endpoints
├── .gitignore
├── requirement.txt
└── README.md
```

## Installation

### Prerequisites

- Python 3.8 or higher
- MySQL database
- pip (Python package manager)

### Steps

1. **Clone the repository**

   ```bash
   git clone <repository-url>
   cd Authentication
   ```

2. **Create a virtual environment** (recommended)

   ```bash
   python -m venv venv

   # On Windows
   venv\Scripts\activate

   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**

   ```bash
   pip install -r requirement.txt
   ```

4. **Set up environment variables**

   Create a `.env` file in the root directory:

   ```env
   database_url=mysql+pymysql://username:password@localhost:3306/database_name
   ```

   Replace:

   - `username` with your MySQL username
   - `password` with your MySQL password
   - `database_name` with your database name

5. **Create the database**

   Make sure your MySQL database exists:

   ```sql
   CREATE DATABASE database_name;
   ```

## Usage

### Running the Application

Start the development server:

```bash
uvicorn app.main:app --reload
```

The API will be available at: `http://localhost:8000`

### API Documentation

FastAPI provides automatic interactive API documentation:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### User Registration

```http
POST /User/register
```

Register a new user.

**Request Body:**

```json
{
  "username": "john_doe",
  "email": "john@example.com",
  "password": "securepassword123",
  "role": "user"
}
```

**Response (201 Created):**

```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "role": "user"
}
```

**Possible Errors:**

- `206`: Email already exists

### User Login

```http
POST /User/login
```

Authenticate a user.

**Request Body:**

```json
{
  "email": "john@example.com",
  "password": "securepassword123"
}
```

**Response (200 OK):**

```json
{
  "message": "Login successful"
}
```

**Possible Errors:**

- `404`: User not found
- `401`: Invalid credentials

## Database Schema

### Users Table

| Column        | Type        | Constraints                        |
| ------------- | ----------- | ---------------------------------- |
| id            | Integer     | Primary Key, Auto-increment        |
| username      | String(50)  | Not Null                           |
| email         | String(120) | Unique, Not Null                   |
| password_hash | String(255) | Not Null                           |
| role          | Enum        | 'user' or 'admin', Default: 'user' |

## User Roles

The system supports two user roles:

- **user**: Standard user with basic permissions
- **admin**: Administrator with elevated permissions

Roles can be specified during registration (defaults to 'user').

## Security Features

- **Password Hashing**: All passwords are hashed using Argon2 (or bcrypt for legacy) before storage
- **Password Verification**: Secure password comparison without exposing plain text
- **Email Validation**: Pydantic EmailStr ensures valid email format
- **Password Requirements**: Minimum 6 characters enforced

### Code Style

The project follows Python best practices and PEP 8 guidelines.

## Contact

For questions or suggestions, please open an issue in the repository.

## Acknowledgments

- FastAPI documentation and community
- SQLAlchemy for the excellent ORM
- Passlib for secure password hashing
