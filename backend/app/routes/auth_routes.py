from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from backend.app.config.database import get_db
from backend.app.models.models import User, UserRole, College, Student
from backend.app.schemas.schemas import (
    LoginRequest,
    PasswordChangeRequest,
    APIResponse,
)
from backend.app.auth.security import (
    verify_password, hash_password, create_access_token,
    get_current_user, validate_password_strength
)
from backend.app.services.audit_service import AuditService
from backend.app.services.student_credential_service import StudentCredentialService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=APIResponse)
def login(login_req: LoginRequest, request: Request, db: Session = Depends(get_db)):
    ident = login_req.get_identifier()
    user = db.query(User).filter(
        (User.username.ilike(ident)) | (User.email.ilike(ident))
    ).first()

    authenticated = False
    if user:
        if StudentCredentialService.verify_credential(user, login_req.password, db):
            authenticated = True

    if not authenticated:
        # Also allow student login via student_code or USN directly
        student = db.query(Student).filter((Student.student_code.ilike(ident)) | (Student.usn.ilike(ident))).first()
        if student:
            st_user = student.user_account or db.query(User).filter(User.student_id == student.id).first()
            if st_user and StudentCredentialService.verify_credential(st_user, login_req.password, db):
                user = st_user
                authenticated = True

    if not user or not authenticated:
        AuditService.log(
            db=db,
            action="LOGIN_FAILED",
            user=None,
            resource="User",
            resource_id=ident,
            details={"attempted_identifier": ident},
            ip_address=request.client.host if request.client else None
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated. Please contact your platform administrator."
        )

    # Update login telemetry
    user.last_login_at = datetime.now(timezone.utc)
    user.failed_login_attempts = 0
    db.commit()

    # Prepare token payload
    college_name = user.college.name if user.college else None
    student_code = user.student.student_code if user.student else None

    token_data = {
        "sub": user.username,
        "user_id": user.id,
        "role": user.role.value,
        "college_id": user.college_id,
        "student_id": user.student_id,
        "must_change_password": user.must_change_password
    }
    
    access_token = create_access_token(data=token_data)

    AuditService.log(
        db=db,
        action="LOGIN_SUCCESS",
        user=user,
        resource="User",
        resource_id=str(user.id),
        details={"role": user.role.value, "username": user.username, "must_change_password": user.must_change_password},
        ip_address=request.client.host if request.client else None
    )

    response_payload = {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role.value,
        "user_id": user.id,
        "username": user.username,
        "full_name": user.full_name or user.username,
        "college_id": user.college_id,
        "college_name": college_name,
        "student_id": user.student_id,
        "student_code": student_code,
        "must_change_password": user.must_change_password,
        "password_changed_at": user.password_changed_at.isoformat() if user.password_changed_at else None,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None
    }

    return APIResponse(success=True, message="Login successful", data=response_payload)

@router.post("/change-password", response_model=APIResponse)
def change_password(
    req: PasswordChangeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    success, msg = StudentCredentialService.change_password(
        db=db,
        user=current_user,
        current_password=req.current_password,
        new_password=req.new_password,
        confirm_password=req.confirm_password
    )

    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=msg
        )

    # Issue fresh token
    token_data = {
        "sub": current_user.username,
        "user_id": current_user.id,
        "role": current_user.role.value,
        "college_id": current_user.college_id,
        "student_id": current_user.student_id,
        "must_change_password": False
    }
    new_token = create_access_token(data=token_data)

    AuditService.log(
        db=db,
        action="PASSWORD_CHANGED",
        user=current_user,
        resource="User",
        resource_id=str(current_user.id),
        details={"username": current_user.username},
        ip_address=request.client.host if request.client else None
    )

    college_name = current_user.college.name if current_user.college else None
    student_code = current_user.student.student_code if current_user.student else None

    return APIResponse(
        success=True,
        message=msg,
        data={
            "access_token": new_token,
            "token_type": "bearer",
            "user_id": current_user.id,
            "username": current_user.username,
            "role": current_user.role.value,
            "full_name": current_user.full_name or current_user.username,
            "email": current_user.email,
            "college_id": current_user.college_id,
            "college_name": college_name,
            "student_id": current_user.student_id,
            "student_code": student_code,
            "must_change_password": False,
            "password_changed_at": current_user.password_changed_at.isoformat() if current_user.password_changed_at else None,
            "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None
        }
    )

@router.post("/reconcile-credentials", response_model=APIResponse)
def reconcile_student_credentials(
    db: Session = Depends(get_db),
    admin: User = Depends(get_current_user)
):
    if admin.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Admin only")
    count = StudentCredentialService.reconcile_student_initial_passwords(db)
    return APIResponse(success=True, message=f"Reconciled {count} student accounts to initial USN convention.", data={"reconciled_count": count})

@router.get("/me", response_model=APIResponse)
def get_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    college_name = current_user.college.name if current_user.college else None
    student_code = current_user.student.student_code if current_user.student else None
    
    return APIResponse(
        success=True,
        data={
            "user_id": current_user.id,
            "email": current_user.email,
            "username": current_user.username,
            "role": current_user.role.value,
            "full_name": current_user.full_name,
            "college_id": current_user.college_id,
            "college_name": college_name,
            "student_id": current_user.student_id,
            "student_code": student_code,
            "is_active": current_user.is_active,
            "must_change_password": current_user.must_change_password,
            "password_changed_at": current_user.password_changed_at.isoformat() if current_user.password_changed_at else None,
            "last_login_at": current_user.last_login_at.isoformat() if current_user.last_login_at else None
        }
    )
