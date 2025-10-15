from fastapi import APIRouter, Depends, status, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app import models
from app.schemas import UserCreate, UserResponse, UserLogin, Token, TokenData, RefreshTokenRequest
from app.database import get_db
from app.auth import hashed_password, verify_password, create_access_token, verify_token, create_refresh_token_entry, verify_refresh_token, revoke_refresh_token, require_role, get_current_admin

router = APIRouter(prefix="/User", tags=["/User"])

security = HTTPBearer()


async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    username = verify_token(credentials.credentials, credentials_exception)
    user = db.query(models.User).filter(
        models.User.username == username).first()
    if user is None:
        raise credentials_exception
    return user


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(
        models.User.email == user.email).first()

    if db_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email already exists")

    hashed_pwd = hashed_password(user.password)
    new_user = models.User(
        username=user.username,
        email=user.email,
        password_hash=hashed_pwd,
        role=user.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.post("/login", response_model=Token)
def login(user: UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(
        models.User.email == user.email).first()

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    if not verify_password(user.password, db_user.password_hash):  # type: ignore
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token = create_access_token(data={"sub": db_user.username})
    refresh_token = create_refresh_token_entry(db, db_user.id)  # type: ignore
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@router.post("/refresh", response_model=Token)
def refresh_token(request: RefreshTokenRequest, db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials"
    )

    # Verify the refresh token
    token_data = verify_refresh_token(
        request.refresh_token, db, credentials_exception)

    # Get the user
    user = db.query(models.User).filter(
        models.User.id == token_data["user_id"]).first()
    if not user:
        raise credentials_exception

    # Revoke the old refresh token
    revoke_refresh_token(db, token_data["refresh_token_id"])

    # Generate new tokens
    access_token = create_access_token(data={"sub": user.username})
    new_refresh_token = create_refresh_token_entry(db, user.id)  # type: ignore

    return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}


@router.get("/me", response_model=UserResponse)
async def get_me(current_user: models.User = Depends(get_current_user)):
    return current_user


@router.get("/admin/users", response_model=list[UserResponse])
async def get_all_users(db: Session = Depends(get_db), current_admin: models.User = Depends(get_current_admin)):
    """
    Admin-only endpoint to get all users in the system
    """
    users = db.query(models.User).all()
    return users


@router.post("/admin/promote/{user_id}")
async def promote_to_admin(user_id: int, db: Session = Depends(get_db), current_admin: models.User = Depends(get_current_admin)):
    """
    Admin-only endpoint to promote a user to admin role
    """
    user = db.query(models.User).filter(models.User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.role = models.UserRole.admin.value  # type: ignore
    db.commit()
    db.refresh(user)
    return {"message": f"User {user.username} promoted to admin"}
