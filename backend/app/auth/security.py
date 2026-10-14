import re
from datetime import datetime, timedelta, timezone
from typing import Optional, Any, Tuple
import jwt
import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from backend.app.config.settings import settings
from backend.app.config.database import get_db
from backend.app.models.models import User, UserRole, Student

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

get_password_hash = hash_password

def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except Exception:
        return False

def validate_password_strength(password: str) -> Tuple[bool, str]:
    """
    Validates password strength according to enterprise security policy:
    - Minimum 8 characters
    - At least one uppercase character
    - At least one lowercase character
    - At least one number
    - At least one special character (!@#$%^&* etc.)
    """
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."
    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    if not re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>\/?]", password):
        return False, "Password must contain at least one special character (!@#$%^&* etc.)."
    return True, "Password meets complexity requirements."

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    now_utc = datetime.now(timezone.utc)
    if expires_delta:
        expire = now_utc + expires_delta
    else:
        expire = now_utc + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({
        "exp": expire,
        "iat": int(now_utc.timestamp())
    })
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials or token expired",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    payload = decode_access_token(token)
    user_id: Optional[int] = payload.get("user_id")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token payload",
            headers={"WWW-Authenticate": "Bearer"},
        )
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or account is deactivated",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    # Invalidate token if issued before password_changed_at or password_reset_at
    iat = payload.get("iat")
    if iat and user.password_changed_at:
        changed_ts = int(user.password_changed_at.replace(tzinfo=timezone.utc).timestamp() if user.password_changed_at.tzinfo is None else user.password_changed_at.timestamp())
        if iat < changed_ts:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session invalidated due to password change. Please log in again with your new credentials.",
                headers={"WWW-Authenticate": "Bearer"},
            )
            
    return user

import secrets
import string

def generate_temporary_password(length: int = 10) -> str:
    """
    Generates a secure temporary password complying with complexity policy:
    - Uppercase, Lowercase, Digits, Special Characters
    """
    length = max(8, length)
    chars = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("@#$%^&*!")
    ]
    pool = string.ascii_letters + string.digits + "@#$%^&*!"
    chars += [secrets.choice(pool) for _ in range(length - 4)]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)

def ensure_student_user_account(
    db: Session,
    student: Student,
    initial_password: Optional[str] = None,
    precomputed_hash: Optional[str] = None
) -> User:
    """
    CRITICAL PROVISIONING GUARD:
    Ensures a single valid active User account exists for the given Student.
    - Role: STUDENT
    - Username: normalized lowercase USN
    - Email: student.email
    - Initial Password: initial_password or Genesis@<USN>
    - must_change_password: True (Requires student to change temporary onboarding password on first login)
    - Zero duplicate accounts
    """
    user = db.query(User).filter(
        (User.student_id == student.id) |
        (User.username == student.usn.strip().lower()) |
        (User.email == student.email.strip().lower())
    ).first()

    if not user:
        if precomputed_hash:
            h_pw = precomputed_hash
        else:
            raw_pw = (initial_password or f"Genesis@{student.usn.strip().upper()}").strip()
            h_pw = hash_password(raw_pw)
        user = User(
            email=student.email.strip().lower(),
            username=student.usn.strip().lower(),
            hashed_password=h_pw,
            role=UserRole.STUDENT,
            full_name=student.name,
            phone=student.phone,
            college_id=student.college_id,
            student_id=student.id,
            must_change_password=True,
            is_active=True
        )
        db.add(user)
        db.flush()
    else:
        user.student_id = student.id
        user.college_id = student.college_id
        user.full_name = student.name
        user.role = UserRole.STUDENT
        user.is_active = True
        db.flush()

    return user

def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation restricted to Administrators only"
        )
    return current_user

def require_tpo(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.TPO and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation restricted to College TPO or Administrators"
        )
    return current_user

def require_student(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != UserRole.STUDENT and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Operation restricted to Students or Administrators"
        )
    return current_user

def verify_college_access(target_college_id: Any, current_user: Any = None):
    """
    CRITICAL MULTI-TENANT ISOLATION GUARD:
    - Admin has global access
    - TPO can access ONLY their own college_id
    - Student can access ONLY their own college_id
    """
    # Polymorphic handling if arguments passed in reverse order (user, college_id)
    if isinstance(target_college_id, User):
        user_obj = target_college_id
        c_id = current_user
    else:
        c_id = target_college_id
        user_obj = current_user

    if user_obj and hasattr(user_obj, "role"):
        if user_obj.role == UserRole.ADMIN:
            return True
        if user_obj.college_id != c_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Cross-college data access is strictly prohibited"
            )
    return True

def verify_student_access(target_student_id: int, current_user: User, db: Session):
    """
    CRITICAL STUDENT ISOLATION GUARD:
    - Admin has global access
    - TPO can access only students in their assigned college
    - Student can access ONLY their own student record
    """
    if current_user.role == UserRole.ADMIN:
        return True
    if current_user.role == UserRole.STUDENT:
        if current_user.student_id != target_student_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You are only permitted to view your own student record"
            )
        return True
    if current_user.role == UserRole.TPO:
        from backend.app.models.models import Student
        student = db.query(Student).filter(Student.id == target_student_id).first()
        if not student or student.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Student does not belong to your college"
            )
        return True
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
