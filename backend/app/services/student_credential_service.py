import re
from datetime import datetime, timezone
from typing import Optional, Tuple, Dict, Any
from sqlalchemy.orm import Session

from backend.app.models.models import User, UserRole, Student
from backend.app.auth.security import hash_password, verify_password, validate_password_strength

class StudentCredentialService:
    """
    CANONICAL STUDENT CREDENTIAL & ONBOARDING SERVICE
    
    Rules:
    1. Student primary login identifier is EMAIL (USN also permitted as fallback identifier).
    2. Initial temporary onboarding password is exact USN.
    3. On provisioning, must_change_password = True.
    4. First login requires immediate password change; change_password seamlessly accepts USN.
    5. After successful password change, must_change_password = False, and USN no longer authenticates.
    """

    @staticmethod
    def provision_student_account(
        db: Session,
        student: Student,
        initial_password: Optional[str] = None
    ) -> User:
        """
        Creates or updates a Student user account with temporary password = USN.
        """
        user = db.query(User).filter(
            (User.student_id == student.id) |
            (User.email == student.email.strip().lower())
        ).first()

        clean_usn = student.usn.strip().upper()
        raw_initial_pw = (initial_password or clean_usn).strip()
        h_pw = hash_password(raw_initial_pw)

        if not user:
            user = User(
                email=student.email.strip().lower(),
                username=clean_usn.lower(),
                hashed_password=h_pw,
                role=UserRole.STUDENT,
                full_name=student.name.strip(),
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
            user.full_name = student.name.strip()
            user.role = UserRole.STUDENT
            user.is_active = True
            if user.must_change_password and not user.password_changed_at:
                user.hashed_password = h_pw
            db.flush()

        return user

    @staticmethod
    def verify_credential(
        user: User,
        entered_password: str,
        db: Session
    ) -> bool:
        """
        Verifies login/change-password credential against stored hash or first-login USN temporary rule.
        """
        if not user:
            return False

        # 1. Standard bcrypt match
        if verify_password(entered_password, user.hashed_password):
            return True

        # 2. First-time student onboarding USN check
        if user.role == UserRole.STUDENT and user.must_change_password and not user.password_changed_at:
            student = user.student or db.query(Student).filter(Student.id == user.student_id).first()
            if student:
                expected_usn = student.usn.strip().upper()
                clean_entered = entered_password.strip()
                if clean_entered.upper() == expected_usn or clean_entered == f"Genesis@{expected_usn}":
                    return True

        return False

    @staticmethod
    def change_password(
        db: Session,
        user: User,
        current_password: str,
        new_password: str,
        confirm_password: str
    ) -> Tuple[bool, str]:
        """
        Changes user password and clears must_change_password flag upon success.
        """
        # 1. Verify current credential
        if not StudentCredentialService.verify_credential(user, current_password, db):
            return False, "Current password is incorrect."

        # 2. Confirm matches
        if new_password != confirm_password:
            return False, "New password and confirmation password do not match."

        # 3. Prevent reuse
        if new_password == current_password:
            return False, "New password cannot be the same as your current temporary password."

        # 4. Check complexity
        is_valid, err_msg = validate_password_strength(new_password)
        if not is_valid:
            return False, err_msg

        # 5. Commit new password
        user.hashed_password = hash_password(new_password)
        user.must_change_password = False
        user.password_changed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(user)
        return True, "Password changed successfully. You can now use your new credentials."

    @staticmethod
    def reconcile_student_initial_passwords(db: Session) -> int:
        """
        Idempotent database migration tool:
        Ensures all unmodified student accounts where must_change_password=True have their
        temporary password hash set to their exact USN.
        """
        students = db.query(Student).all()
        reconciled_count = 0

        for st in students:
            user = db.query(User).filter(
                (User.student_id == st.id) |
                (User.email == st.email.strip().lower())
            ).first()

            if user and user.must_change_password and not user.password_changed_at:
                clean_usn = st.usn.strip().upper()
                # Check if current hash is not USN
                if not verify_password(clean_usn, user.hashed_password):
                    user.hashed_password = hash_password(clean_usn)
                    reconciled_count += 1
            elif not user:
                StudentCredentialService.provision_student_account(db, st)
                reconciled_count += 1

        db.commit()
        return reconciled_count
