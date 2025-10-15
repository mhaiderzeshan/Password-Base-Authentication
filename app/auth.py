from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from typing import Optional, Annotated, Final, Dict, Any
import secrets
import os
from fastapi import HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.models import RefreshToken, User, UserRole
from app.database import get_db
from dotenv import load_dotenv

load_dotenv()


pwd_contex = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")


_secret = os.getenv("SECRET_KEY")
if _secret is None:
    raise ValueError("SECRET_KEY environment variable not set")

SECRET_KEY: Final[str] = _secret

_algorithm = os.getenv("ALGORITHM")
if _algorithm is None:
    raise ValueError("ALGORITHM environment variable not set")

ALGORITHM: Final[str] = _algorithm

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))


def hashed_password(password: str) -> str:
    """
    function to create the hash for plain password

    Argument:password - the user enter the plain password

    return: password in hashes using Argon2
    """

    return pwd_contex.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    function that compares the plain password with hashed password

    Arguments:
    plain_password - the password that user enter
    hashed_password - the hashed password stored in database 

    return - boolean: true or false
    """
    return pwd_contex.verify(plain_password, hashed_password)


def create_access_token(
    data: Dict[str, Any],
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Create a signed JWT token for access.

    Args:
        data: the payload data to include in the token (e.g. {"sub": user_id, "role": "admin"})
        expires_delta: optional timedelta to override default expiry

    Returns:
        A JWT token string.
    """
    to_encode = data.copy()

    now = datetime.utcnow()
    if expires_delta:
        expire = now + expires_delta
    else:
        expire = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire, "iat": now})

    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str, credentials_exception) -> str:
    """
    This function verifies the token and the user(like they are who they claim to be)

    Argument:
    token - the jwt token that is passed to verify

    credentials_exception - raise exception if something goes wrong

    return: str of the username
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None or not isinstance(username, str):
            raise credentials_exception
        return username
    except JWTError:
        raise credentials_exception


def create_refresh_token():
    """
    Create a secure refresh token using secrets module

    return: str of the refresh token
    """
    return secrets.token_urlsafe(32)


def verify_refresh_token(refresh_token: str, db, credentials_exception) -> dict:
    """
    Verify the refresh token against the database

    Argument:
    refresh_token - the refresh token to verify
    db - database session
    credentials_exception - exception to raise if invalid

    return: dict with user_id and refresh_token_id
    """
    from app.models import RefreshToken
    try:
        db_refresh_token = db.query(RefreshToken).filter(
            RefreshToken.token == refresh_token
        ).first()

        if not db_refresh_token:
            raise credentials_exception

        # Check if token is expired
        if datetime.utcnow() > db_refresh_token.expires_at:
            # Delete expired token
            db.delete(db_refresh_token)
            db.commit()
            raise credentials_exception

        return {
            "user_id": db_refresh_token.user_id,
            "refresh_token_id": db_refresh_token.id
        }

    except Exception:
        raise credentials_exception


def create_refresh_token_entry(db, user_id: int) -> str:
    """
    Create a new refresh token entry in the database

    Arguments:
    db - database session
    user_id - the user id for whom to create the token

    return: the refresh token string
    """

    # Clean up expired tokens for this user
    db.query(RefreshToken).filter(
        RefreshToken.user_id == user_id,
        RefreshToken.expires_at < datetime.utcnow()
    ).delete()
    db.commit()

    # Generate new refresh token
    refresh_token = create_refresh_token()
    expires_at = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)

    new_refresh_token = RefreshToken(
        token=refresh_token,
        user_id=user_id,
        expires_at=expires_at
    )

    db.add(new_refresh_token)
    db.commit()
    db.refresh(new_refresh_token)

    return refresh_token


def revoke_refresh_token(db, refresh_token_id: int):
    """
    Revoke a refresh token by deleting it from the database

    Arguments:
    db - database session
    refresh_token_id - the id of the refresh token to revoke
    """
    db.query(RefreshToken).filter(RefreshToken.id == refresh_token_id).delete()
    db.commit()


def get_current_user(token: str, db: Session) -> User:
    """
    Get current user from token and database

    Arguments:
    token - JWT token string
    db - database session

    return: User object
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    username = verify_token(token, credentials_exception)
    user = db.query(User).filter(User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


def require_role(required_role: str):
    """
    Dependency function to require a specific user role

    Arguments:
    required_role - the role string (e.g., "admin", "user")

    return: dependency function
    """
    def dependency(
        credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
        db: Annotated[Session, Depends(get_db)]
    ) -> User:
        user = get_current_user(credentials.credentials, db)
        if user.role.value != required_role:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_role}"
            )
        return user
    return dependency


async def get_current_admin(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    db: Annotated[Session, Depends(get_db)]
) -> User:
    """
    Dependency to get current user with admin role
    Arguments:
    credentials - HTTPAuthorizationCredentials
    db - database session
    return: User object with admin role
    """
    user = get_current_user(credentials.credentials, db)
    if user.role != UserRole.admin:  # type: ignore
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return user
