import io
import os
import csv
import zipfile
from typing import List, Optional, Dict, Any
from backend.app.reports.pdf_generator import resolve_report_file_path
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Request, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
import pandas as pd

from backend.app.config.database import get_db
from backend.app.models.models import (
    College, User, UserRole, Student, Report, ReportStatus,
    AssessmentResult, Assessment, AssessmentCategory, PsychometricResult,
    CareerAnalysis, SkillGap, BatchStudent, AssessmentBatch
)
from backend.app.schemas.schemas import (
    CollegeCreate, CollegeUpdate, CollegeOut, APIResponse, StudentOut,
    TPOUpdateRequest, PasswordResetResponse
)
from backend.app.auth.security import (
    get_current_user, require_admin, require_tpo, verify_college_access, hash_password
)
from backend.app.services.audit_service import AuditService

router = APIRouter(prefix="/colleges", tags=["Colleges & TPO Management"])

@router.post("", response_model=APIResponse)
@router.post("/", response_model=APIResponse, include_in_schema=False)
def create_college(
    college_in: CollegeCreate,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    code_clean = college_in.code.strip().upper()
    
    # 1. Check uniqueness of College Code / ID
    existing_code = db.query(College).filter(College.code == code_clean).first()
    if existing_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"College ID '{code_clean}' already exists. College IDs must be strictly unique."
        )

    # 2. Check uniqueness of TPO email & username
    existing_user = db.query(User).filter(
        (User.email == college_in.tpo_email.strip().lower()) |
        (User.username == college_in.tpo_username.strip().lower())
    ).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A user account with this TPO email or username already exists."
        )

    # 3. Create College
    new_college = College(
        name=college_in.name.strip(),
        code=code_clean,
        address=college_in.address,
        academic_year=college_in.academic_year,
        tpo_name=college_in.tpo_name.strip(),
        tpo_email=college_in.tpo_email.strip().lower(),
        tpo_phone=college_in.tpo_phone
    )
    db.add(new_college)
    db.flush()

    # 4. Create TPO User Account
    tpo_user = User(
        email=college_in.tpo_email.strip().lower(),
        username=college_in.tpo_username.strip().lower(),
        hashed_password=hash_password(college_in.tpo_initial_password),
        role=UserRole.TPO,
        full_name=college_in.tpo_name.strip(),
        phone=college_in.tpo_phone,
        college_id=new_college.id,
        is_active=True
    )
    db.add(tpo_user)
    db.commit()
    db.refresh(new_college)

    AuditService.log(
        db=db,
        action="COLLEGE_CREATED",
        user=admin,
        resource="College",
        resource_id=str(new_college.id),
        details={"college_code": new_college.code, "name": new_college.name, "tpo_username": tpo_user.username},
        ip_address=request.client.host if request.client else None
    )

    data = {
        "id": new_college.id,
        "code": new_college.code,
        "name": new_college.name,
        "address": new_college.address,
        "academic_year": new_college.academic_year,
        "tpo_name": new_college.tpo_name,
        "tpo_email": new_college.tpo_email,
        "tpo_phone": new_college.tpo_phone,
        "student_count": 0,
        "created_at": new_college.created_at.isoformat()
    }
    return APIResponse(success=True, message="College and TPO account created successfully", data=data)

@router.get("", response_model=APIResponse)
@router.get("/", response_model=APIResponse, include_in_schema=False)
def list_colleges(
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    colleges = db.query(College).order_by(College.name.asc()).all()
    result = []
    for c in colleges:
        st_count = db.query(func.count(Student.id)).filter(Student.college_id == c.id).scalar() or 0
        result.append({
            "id": c.id,
            "code": c.code,
            "name": c.name,
            "address": c.address,
            "academic_year": c.academic_year,
            "tpo_name": c.tpo_name,
            "tpo_email": c.tpo_email,
            "tpo_phone": c.tpo_phone,
            "student_count": st_count,
            "created_at": c.created_at.isoformat()
        })
    return APIResponse(success=True, data=result)

@router.get("/{college_id}", response_model=APIResponse)
def get_college_details(
    college_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(college_id, current_user)
    
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
        
    st_count = db.query(func.count(Student.id)).filter(Student.college_id == college.id).scalar() or 0
    data = {
        "id": college.id,
        "code": college.code,
        "name": college.name,
        "address": college.address,
        "academic_year": college.academic_year,
        "tpo_name": college.tpo_name,
        "tpo_email": college.tpo_email,
        "tpo_phone": college.tpo_phone,
        "student_count": st_count,
        "created_at": college.created_at.isoformat()
    }
    return APIResponse(success=True, data=data)

@router.put("/{college_id}", response_model=APIResponse)
def update_college(
    college_id: int,
    college_in: CollegeUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
        
    if college_in.name:
        college.name = college_in.name.strip()
    if college_in.address is not None:
        college.address = college_in.address
    if college_in.academic_year:
        college.academic_year = college_in.academic_year
    if college_in.tpo_name:
        college.tpo_name = college_in.tpo_name
    if college_in.tpo_phone:
        college.tpo_phone = college_in.tpo_phone
    if college_in.tpo_email:
        college.tpo_email = college_in.tpo_email

    db.commit()
    return APIResponse(success=True, message="College updated successfully")

@router.get("/{college_id}/tpo", response_model=APIResponse)
def get_college_tpo(
    college_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
        
    tpo_user = db.query(User).filter(
        User.college_id == college_id,
        User.role == UserRole.TPO
    ).first()
    
    password_status = "Initial Password"
    if tpo_user:
        if tpo_user.must_change_password:
            password_status = "Reset Required"
        elif tpo_user.password_changed_at:
            password_status = "Password Changed"
            
    data = {
        "college_id": college.id,
        "college_name": college.name,
        "tpo_name": college.tpo_name,
        "full_name": (tpo_user.full_name if tpo_user else college.tpo_name) or college.tpo_name,
        "tpo_email": college.tpo_email,
        "email": college.tpo_email,
        "tpo_phone": college.tpo_phone,
        "phone": college.tpo_phone,
        "tpo_username": tpo_user.username if tpo_user else None,
        "username": tpo_user.username if tpo_user else None,
        "user_id": tpo_user.id if tpo_user else None,
        "is_active": tpo_user.is_active if tpo_user else True,
        "account_status": "Active" if (tpo_user and tpo_user.is_active) else "Deactivated",
        "must_change_password": tpo_user.must_change_password if tpo_user else False,
        "password_status": password_status,
        "last_login_at": tpo_user.last_login_at.isoformat() if (tpo_user and tpo_user.last_login_at) else None,
        "password_changed_at": tpo_user.password_changed_at.isoformat() if (tpo_user and tpo_user.password_changed_at) else None
    }
    return APIResponse(success=True, data=data)

@router.put("/{college_id}/tpo", response_model=APIResponse)
def update_college_tpo(
    college_id: int,
    req: TPOUpdateRequest,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
        
    tpo_user = db.query(User).filter(
        User.college_id == college_id,
        User.role == UserRole.TPO
    ).first()
    
    if req.tpo_email:
        new_email = req.tpo_email.strip().lower()
        existing_email = db.query(User).filter(User.email == new_email, User.id != (tpo_user.id if tpo_user else 0)).first()
        if existing_email:
            raise HTTPException(status_code=400, detail="This email is already in use by another account.")
        college.tpo_email = new_email
        if tpo_user:
            tpo_user.email = new_email
            
    if req.tpo_username:
        new_username = req.tpo_username.strip().lower()
        existing_uname = db.query(User).filter(User.username == new_username, User.id != (tpo_user.id if tpo_user else 0)).first()
        if existing_uname:
            raise HTTPException(status_code=400, detail="This username is already taken.")
        if tpo_user:
            tpo_user.username = new_username
            
    if req.tpo_name:
        college.tpo_name = req.tpo_name.strip()
        if tpo_user:
            tpo_user.full_name = req.tpo_name.strip()
            
    if req.tpo_phone is not None:
        college.tpo_phone = req.tpo_phone.strip() if req.tpo_phone else None
        if tpo_user:
            tpo_user.phone = req.tpo_phone.strip() if req.tpo_phone else None
            
    db.commit()
    
    AuditService.log(
        db=db,
        action="TPO_UPDATED",
        user=admin,
        resource="College",
        resource_id=str(college.id),
        details={"college_id": college.id, "tpo_name": college.tpo_name, "tpo_email": college.tpo_email},
        ip_address=request.client.host if request.client else None
    )
    
    return APIResponse(
        success=True,
        message="TPO information updated successfully.",
        data={
            "college_id": college.id,
            "tpo_name": college.tpo_name,
            "full_name": (tpo_user.full_name if tpo_user else college.tpo_name) or college.tpo_name,
            "tpo_email": college.tpo_email,
            "email": college.tpo_email,
            "tpo_phone": college.tpo_phone,
            "phone": college.tpo_phone,
            "tpo_username": tpo_user.username if tpo_user else None,
            "username": tpo_user.username if tpo_user else None
        }
    )

@router.post("/{college_id}/tpo/reset-password", response_model=APIResponse)
def reset_tpo_password(
    college_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    from datetime import datetime, timezone
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")
        
    tpo_user = db.query(User).filter(
        User.college_id == college_id,
        User.role == UserRole.TPO
    ).first()
    
    temp_pw = f"TpoTemp@{college.code.upper()}2026!"
    if not tpo_user:
        tpo_user = User(
            email=college.tpo_email or f"tpo_{college.code.lower()}@example.com",
            username=f"tpo_{college.code.lower()}",
            hashed_password=hash_password(temp_pw),
            role=UserRole.TPO,
            full_name=college.tpo_name or f"TPO ({college.name})",
            phone=college.tpo_phone,
            college_id=college.id,
            must_change_password=True,
            password_reset_at=datetime.now(timezone.utc),
            is_active=True
        )
        db.add(tpo_user)
    else:
        tpo_user.hashed_password = hash_password(temp_pw)
        tpo_user.must_change_password = True
        tpo_user.password_reset_at = datetime.now(timezone.utc)
        
    db.commit()
    
    AuditService.log(
        db=db,
        action="TPO_PASSWORD_RESET",
        user=admin,
        resource="User",
        resource_id=str(tpo_user.id),
        details={"college_id": college.id, "tpo_username": tpo_user.username},
        ip_address=request.client.host if request.client else None
    )
    
    return APIResponse(
        success=True,
        message="TPO password reset successfully. Please provide this temporary password to the TPO.",
        data={
            "temporary_password": temp_pw,
            "must_change_password": True,
            "user_id": tpo_user.id,
            "username": tpo_user.username,
            "tpo_name": college.tpo_name
        }
    )

@router.post("/{college_id}/tpo/toggle-status", response_model=APIResponse)
def toggle_tpo_status(
    college_id: int,
    request: Request,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    tpo_user = db.query(User).filter(
        User.college_id == college_id,
        User.role == UserRole.TPO
    ).first()
    if not tpo_user:
        raise HTTPException(status_code=404, detail="TPO user account not found for this college.")
        
    tpo_user.is_active = not tpo_user.is_active
    db.commit()
    
    action = "TPO_ENABLED" if tpo_user.is_active else "TPO_DISABLED"
    AuditService.log(
        db=db,
        action=action,
        user=admin,
        resource="User",
        resource_id=str(tpo_user.id),
        details={"college_id": college_id, "is_active": tpo_user.is_active},
        ip_address=request.client.host if request.client else None
    )
    
    return APIResponse(
        success=True,
        message=f"TPO account {'activated' if tpo_user.is_active else 'deactivated'} successfully.",
        data={"is_active": tpo_user.is_active}
    )

@router.post("/{college_id}/students/upload", response_model=APIResponse)
@router.post("/{college_id}/students/bulk-upload", response_model=APIResponse)
async def upload_students_data(
    college_id: int,
    file: UploadFile = File(...),
    preview_only: bool = Form(False),
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from backend.app.auth.security import ensure_student_user_account
    verify_college_access(college_id, current_user)
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    content = await file.read()
    filename = file.filename.lower()
    
    try:
        if filename.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(content))
        elif filename.endswith((".xlsx", ".xls")):
            df = pd.read_excel(io.BytesIO(content))
        else:
            raise HTTPException(status_code=400, detail="Invalid file format. Please upload a .csv or .xlsx file.")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    # Standardize column headers
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    
    # Required columns: name, usn, email, department
    col_mapping = {}
    for col in df.columns:
        if col in ["name", "student_name", "full_name"]:
            col_mapping["name"] = col
        elif col in ["usn", "roll_no", "registration_no", "reg_no"]:
            col_mapping["usn"] = col
        elif col in ["email", "student_email", "email_id"]:
            col_mapping["email"] = col
        elif col in ["department", "dept", "branch"]:
            col_mapping["department"] = col
        elif col in ["phone", "mobile", "contact"]:
            col_mapping["phone"] = col
        elif col in ["semester", "sem"]:
            col_mapping["semester"] = col

    missing_cols = [req for req in ["name", "usn", "email", "department"] if req not in col_mapping]
    if missing_cols:
        raise HTTPException(
            status_code=400,
            detail=f"Uploaded file is missing required columns: {', '.join(missing_cols)}. File must contain Name, USN, Email, and Department."
        )

    # Validate each row
    existing_usns = set(
        db.query(Student.usn).filter(Student.college_id == college_id).all()
    )
    existing_usn_set = {u[0].upper() for u in existing_usns}

    file_usns = set()
    validated_rows = []
    duplicate_file_usns = []
    valid_count = 0
    invalid_count = 0

    for idx, row in df.iterrows():
        row_num = idx + 2
        name = str(row.get(col_mapping["name"], "")).strip()
        usn = str(row.get(col_mapping["usn"], "")).strip().upper()
        email = str(row.get(col_mapping["email"], "")).strip().lower()
        dept = str(row.get(col_mapping["department"], "Engineering")).strip()
        phone = str(row.get(col_mapping.get("phone", ""), "")).strip() if "phone" in col_mapping else None
        sem_val = row.get(col_mapping.get("semester", 6), 6)
        try:
            sem = int(sem_val) if pd.notna(sem_val) else 6
        except:
            sem = 6

        errors = []
        if not name or name == "nan":
            errors.append("Student Name is required")
        if not usn or usn == "NAN":
            errors.append("USN is required")
        if not email or "@" not in email or email == "nan":
            errors.append("Valid Email is required")
        
        if usn in existing_usn_set:
            errors.append(f"USN '{usn}' already exists in this college")
        if usn in file_usns:
            errors.append(f"Duplicate USN '{usn}' found within this uploaded file")
            duplicate_file_usns.append(usn)
        
        file_usns.add(usn)
        is_valid = len(errors) == 0

        if is_valid:
            valid_count += 1
        else:
            invalid_count += 1

        validated_rows.append({
            "row_number": row_num,
            "name": name,
            "usn": usn,
            "email": email,
            "phone": phone if phone != "nan" else None,
            "department": dept,
            "branch": dept,
            "semester": sem,
            "is_valid": is_valid,
            "errors": errors
        })

    # If preview mode requested, return validation summary
    if preview_only:
        return APIResponse(
            success=True,
            message="Validation completed",
            data={
                "total_rows": len(df),
                "valid_rows_count": valid_count,
                "invalid_rows_count": invalid_count,
                "duplicate_usns": list(set(duplicate_file_usns)),
                "rows": validated_rows[:50]
            }
        )

    # Otherwise, commit valid records
    created_students = 0
    for r in validated_rows:
        if not r["is_valid"]:
            continue
        
        student_code = f"{college.code}-{r['usn']}"
        new_student = Student(
            college_id=college.id,
            student_code=student_code,
            usn=r["usn"],
            name=r["name"],
            email=r["email"],
            phone=r["phone"],
            department=r["department"],
            branch=r["branch"],
            semester=r["semester"],
            academic_year=college.academic_year
        )
        db.add(new_student)
        db.flush()

        # Provision student login account with must_change_password=True
        ensure_student_user_account(db=db, student=new_student)
        created_students += 1

    db.commit()

    AuditService.log(
        db=db,
        action="STUDENTS_BATCH_UPLOADED",
        user=current_user,
        resource="College",
        resource_id=str(college.id),
        details={"total_rows": len(df), "created_count": created_students, "invalid_count": invalid_count}
    )

    return APIResponse(
        success=True,
        message=f"Successfully imported {created_students} students for {college.name}.",
        data={
            "created_count": created_students,
            "imported_count": created_students,
            "skipped_invalid_count": invalid_count,
            "total_rows": len(df)
        }
    )

def escape_csv_cell(val: Any) -> str:
    """Escapes leading formula trigger characters (=, +, -, @, tab, cr) to protect against CSV formula injection."""
    if val is None:
        return ""
    s = str(val).strip()
    if s.startswith(("=", "+", "-", "@", "\t", "\r")):
        return f"'{s}"
    return s

def fetch_student_directory_records(
    db: Session,
    college_id: int,
    batch_id: Optional[int] = None,
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = None,
    assessment_status: Optional[str] = None,
    report_status: Optional[str] = None,
    sort_by: Optional[str] = "name",
    sort_order: Optional[str] = "asc"
) -> List[Dict[str, Any]]:
    """
    Fetches, joins, enriches, filters, and sorts the complete TPO student directory.
    Uses canonical BatchStudent point-in-time snapshots and AssessmentResult scores.
    """
    if batch_id:
        query = db.query(Student, BatchStudent).join(BatchStudent, BatchStudent.student_id == Student.id).filter(
            Student.college_id == college_id,
            BatchStudent.batch_id == batch_id
        )
        if search:
            s = f"%{search.strip()}%"
            query = query.filter(
                (func.coalesce(BatchStudent.name_snapshot, Student.name).ilike(s)) |
                (func.coalesce(BatchStudent.usn_snapshot, Student.usn).ilike(s)) |
                (func.coalesce(BatchStudent.student_code_snapshot, Student.student_code).ilike(s)) |
                (func.coalesce(BatchStudent.email_snapshot, Student.email).ilike(s))
            )
        if department:
            query = query.filter(func.coalesce(BatchStudent.department_snapshot, Student.department) == department)
        if semester:
            query = query.filter(func.coalesce(BatchStudent.semester_snapshot, Student.semester) == semester)

        raw_pairs = query.all()
    else:
        query = db.query(Student).filter(Student.college_id == college_id)
        if search:
            s = f"%{search.strip()}%"
            query = query.filter(
                (Student.name.ilike(s)) | (Student.usn.ilike(s)) | (Student.student_code.ilike(s)) | (Student.email.ilike(s))
            )
        if department:
            query = query.filter(Student.department == department)
        if semester:
            query = query.filter(Student.semester == semester)

        students = query.all()
        # Find latest batch enrollment per student to resolve accurate batch metadata and snapshots
        st_ids = [st.id for st in students]
        latest_bs_map: Dict[int, BatchStudent] = {}
        if st_ids:
            all_bs = db.query(BatchStudent).filter(BatchStudent.student_id.in_(st_ids)).order_by(BatchStudent.created_at.desc()).all()
            for b_record in all_bs:
                if b_record.student_id not in latest_bs_map:
                    latest_bs_map[b_record.student_id] = b_record
        raw_pairs = [(st, latest_bs_map.get(st.id)) for st in students]

    # Preload batch cache for fast name/code resolution
    all_col_batches = {b.id: b for b in db.query(AssessmentBatch).filter(AssessmentBatch.college_id == college_id).all()}

    enriched = []
    for st, bs in raw_pairs:
        # Resolve identity snapshot
        st_name = bs.name if (bs and bs.name) else st.name
        st_usn = bs.usn if (bs and bs.usn) else st.usn
        st_code = bs.student_code if (bs and bs.student_code) else st.student_code
        st_email = bs.email if (bs and bs.email) else st.email
        st_phone = bs.phone if (bs and bs.phone) else st.phone
        st_dept = bs.department if (bs and bs.department) else st.department
        st_branch = (bs.branch or bs.department) if bs else (st.branch or st.department)
        st_sem = bs.semester if (bs and bs.semester) else st.semester
        curr_batch_id = bs.batch_id if bs else batch_id
        curr_batch = all_col_batches.get(curr_batch_id) if curr_batch_id else None
        st_sec = bs.section_snapshot if bs else getattr(st, "section", "A")
        st_acad = bs.academic_year_snapshot if bs else st.academic_year

        # Assessment results (scoped to batch if batch_id provided)
        q_ass = db.query(AssessmentResult).filter(AssessmentResult.student_id == st.id)
        q_psy = db.query(PsychometricResult).filter(PsychometricResult.student_id == st.id)
        q_ca = db.query(CareerAnalysis).filter(CareerAnalysis.student_id == st.id)
        q_rep = db.query(Report).filter(Report.student_id == st.id)

        if batch_id:
            q_ass = q_ass.filter(AssessmentResult.batch_id == batch_id)
            q_psy = q_psy.filter(PsychometricResult.batch_id == batch_id)
            q_ca = q_ca.filter(CareerAnalysis.batch_id == batch_id)
            q_rep = q_rep.filter(Report.batch_id == batch_id)

        results = q_ass.all()
        psy = q_psy.first()
        ca = q_ca.first()
        rep = q_rep.first()

        tech_obt, tech_max = 0.0, 20.0
        verb_obt, verb_max = 0.0, 20.0
        apt_obt, apt_max = 0.0, 20.0

        for r in results:
            cat = r.assessment.category if r.assessment else None
            score_val = float(r.score or 0.0)
            max_val = float(r.assessment.total_marks if (r.assessment and r.assessment.total_marks) else (r.max_score or r.total_questions or 20.0))
            if cat == AssessmentCategory.TECHNICAL:
                tech_obt, tech_max = score_val, max_val
            elif cat == AssessmentCategory.VERBAL:
                verb_obt, verb_max = score_val, max_val
            elif cat == AssessmentCategory.APTITUDE:
                apt_obt, apt_max = score_val, max_val

        tech_pct = round((tech_obt / tech_max) * 100.0, 1) if tech_max > 0 else 0.0
        verb_pct = round((verb_obt / verb_max) * 100.0, 1) if verb_max > 0 else 0.0
        apt_pct = round((apt_obt / apt_max) * 100.0, 1) if apt_max > 0 else 0.0

        tot_obt = tech_obt + verb_obt + apt_obt
        tot_max = tech_max + verb_max + apt_max
        tot_pct = round((tot_obt / tot_max) * 100.0, 1) if tot_max > 0 else 0.0

        ass_status = "COMPLETED" if len(results) > 0 else "PENDING"
        psy_status = "COMPLETED" if (psy and psy.trait_scores) else "PENDING"
        ai_status = "COMPLETED" if ca else "PENDING"
        ca_status = "COMPLETED" if ca else "PENDING"
        rep_status_val = rep.status.value if rep else "NOT_GENERATED"

        # Apply secondary filters
        if assessment_status and ass_status != assessment_status.upper():
            continue
        if report_status and rep_status_val != report_status.upper():
            continue

        enriched.append({
            "id": st.id,
            "student_id": st.id,
            "college_id": st.college_id,
            "batch_id": curr_batch_id,
            "batch_code": curr_batch.batch_code if curr_batch else "N/A",
            "batch_name": curr_batch.name if curr_batch else "N/A",
            "student_code": st_code,
            "usn": st_usn,
            "name": st_name,
            "email": st_email,
            "phone": st_phone,
            "department": st_dept,
            "branch": st_branch,
            "semester": st_sem,
            "section": st_sec,
            "academic_year": st_acad,
            "assessment_status": ass_status,
            "has_assessment_data": len(results) > 0,
            "technical_score": tech_obt,
            "technical_max": tech_max,
            "technical_percentage": tech_pct,
            "verbal_score": verb_obt,
            "verbal_max": verb_max,
            "verbal_percentage": verb_pct,
            "aptitude_score": apt_obt,
            "aptitude_max": apt_max,
            "aptitude_percentage": apt_pct,
            "overall_score": tot_obt,
            "overall_max": tot_max,
            "overall_percentage": tot_pct,
            "psychometric_status": psy_status,
            "has_psychometric_data": psy_status == "COMPLETED",
            "ai_status": ai_status,
            "career_status": ca_status,
            "has_report": rep is not None,
            "report_status": rep_status_val,
            "report_id": rep.id if rep else None,
            "report_version": rep.report_version if rep else 1,
            "has_pdf": bool(rep and rep.pdf_path and os.path.exists(rep.pdf_path)),
            "generated_at": rep.generated_at.isoformat() if (rep and rep.generated_at) else None,
            "published_at": rep.published_at.isoformat() if (rep and rep.published_at) else None,
            "created_at": st.created_at.isoformat()
        })

    # Sort records
    reverse = (sort_order or "asc").lower() == "desc"
    sort_key_map = {
        "name": lambda x: (x.get("name") or "").lower(),
        "usn": lambda x: (x.get("usn") or "").lower(),
        "department": lambda x: (x.get("department") or "").lower(),
        "semester": lambda x: x.get("semester") or 0,
        "technical_score": lambda x: x.get("technical_score") or 0.0,
        "verbal_score": lambda x: x.get("verbal_score") or 0.0,
        "aptitude_score": lambda x: x.get("aptitude_score") or 0.0,
        "overall_score": lambda x: x.get("overall_score") or 0.0,
        "report_status": lambda x: (x.get("report_status") or "").lower()
    }
    key_fn = sort_key_map.get((sort_by or "name").lower(), sort_key_map["name"])
    enriched.sort(key=key_fn, reverse=reverse)

    return enriched

@router.get("/{college_id}/students", response_model=APIResponse)
def list_college_students(
    college_id: int,
    batch_id: Optional[int] = Query(None),
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = Query(None),
    assessment_status: Optional[str] = Query(None),
    report_status: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("name"),
    sort_order: Optional[str] = Query("asc"),
    limit: int = Query(500, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(college_id, current_user)
    
    all_students = fetch_student_directory_records(
        db=db,
        college_id=college_id,
        batch_id=batch_id,
        search=search,
        department=department,
        semester=semester,
        assessment_status=assessment_status,
        report_status=report_status,
        sort_by=sort_by,
        sort_order=sort_order
    )

    total = len(all_students)
    paginated = all_students[offset : offset + limit]

    return APIResponse(success=True, data={"total": total, "students": paginated, "items": paginated})

@router.get("/{college_id}/students/export-csv")
def export_college_students_csv(
    college_id: int,
    batch_id: Optional[int] = Query(None),
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = Query(None),
    assessment_status: Optional[str] = Query(None),
    report_status: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("name"),
    sort_order: Optional[str] = Query("asc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(college_id, current_user)
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first() if batch_id else None

    students = fetch_student_directory_records(
        db=db,
        college_id=college_id,
        batch_id=batch_id,
        search=search,
        department=department,
        semester=semester,
        assessment_status=assessment_status,
        report_status=report_status,
        sort_by=sort_by,
        sort_order=sort_order
    )

    csv_buffer = io.StringIO()
    writer = csv.writer(csv_buffer)

    headers = [
        "Sl. No.", "Batch Code", "Student Name", "USN", "Email", "Department", "Semester", "Section", "Academic Year",
        "Technical Score", "Technical Max", "Technical %",
        "Verbal Score", "Verbal Max", "Verbal %",
        "Aptitude Score", "Aptitude Max", "Aptitude %",
        "Overall Score", "Overall Max", "Overall %",
        "Assessment Status", "Psychometric Status", "Career Analysis Status",
        "Report Status", "Report Version", "Published Date"
    ]
    writer.writerow(headers)

    for idx, s in enumerate(students, 1):
        row = [
            str(idx),
            escape_csv_cell(s.get("batch_code", "N/A")),
            escape_csv_cell(s["name"]),
            escape_csv_cell(s["usn"]),
            escape_csv_cell(s["email"]),
            escape_csv_cell(s["department"]),
            escape_csv_cell(s["semester"]),
            escape_csv_cell(s["section"]),
            escape_csv_cell(s["academic_year"]),
            escape_csv_cell(s["technical_score"]),
            escape_csv_cell(s["technical_max"]),
            escape_csv_cell(s["technical_percentage"]),
            escape_csv_cell(s["verbal_score"]),
            escape_csv_cell(s["verbal_max"]),
            escape_csv_cell(s["verbal_percentage"]),
            escape_csv_cell(s["aptitude_score"]),
            escape_csv_cell(s["aptitude_max"]),
            escape_csv_cell(s["aptitude_percentage"]),
            escape_csv_cell(s["overall_score"]),
            escape_csv_cell(s["overall_max"]),
            escape_csv_cell(s["overall_percentage"]),
            escape_csv_cell(s["assessment_status"]),
            escape_csv_cell(s["psychometric_status"]),
            escape_csv_cell(s["career_status"]),
            escape_csv_cell(s["report_status"]),
            escape_csv_cell(s["report_version"]),
            escape_csv_cell(s["published_at"] or "N/A")
        ]
        writer.writerow(row)

    csv_buffer.seek(0)
    filename = f"{college.code}_{batch.batch_code if batch else 'All_Batches'}_Students_Directory.csv"

    AuditService.log(
        db=db,
        action="STUDENTS_DIRECTORY_EXPORTED_CSV",
        user=current_user,
        resource="College",
        resource_id=str(college_id),
        details={"rows_count": len(students), "batch_id": batch_id}
    )

    return StreamingResponse(
        io.BytesIO(csv_buffer.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/{college_id}/students/export-xlsx")
def export_college_students_xlsx(
    college_id: int,
    batch_id: Optional[int] = Query(None),
    search: Optional[str] = None,
    department: Optional[str] = None,
    semester: Optional[int] = Query(None),
    assessment_status: Optional[str] = Query(None),
    report_status: Optional[str] = Query(None),
    sort_by: Optional[str] = Query("name"),
    sort_order: Optional[str] = Query("asc"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(college_id, current_user)
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first() if batch_id else None

    students = fetch_student_directory_records(
        db=db,
        college_id=college_id,
        batch_id=batch_id,
        search=search,
        department=department,
        semester=semester,
        assessment_status=assessment_status,
        report_status=report_status,
        sort_by=sort_by,
        sort_order=sort_order
    )

    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Student Directory"

    headers = [
        "Sl. No.", "Batch Code", "Student Name", "USN", "Email", "Department", "Semester", "Section", "Academic Year",
        "Technical Score", "Technical Max", "Technical %",
        "Verbal Score", "Verbal Max", "Verbal %",
        "Aptitude Score", "Aptitude Max", "Aptitude %",
        "Overall Score", "Overall Max", "Overall %",
        "Assessment Status", "Psychometric Status", "Career Analysis Status",
        "Report Status", "Report Version", "Published Date"
    ]

    # Header styling
    header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    align_center = Alignment(horizontal="center", vertical="center")
    align_left = Alignment(horizontal="left", vertical="center")

    ws.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = align_center

    for idx, s in enumerate(students, 1):
        row = [
            idx,
            escape_csv_cell(s.get("batch_code", "N/A")),
            escape_csv_cell(s["name"]),
            escape_csv_cell(s["usn"]),
            escape_csv_cell(s["email"]),
            escape_csv_cell(s["department"]),
            s["semester"],
            escape_csv_cell(s["section"]),
            escape_csv_cell(s["academic_year"]),
            s["technical_score"],
            s["technical_max"],
            s["technical_percentage"],
            s["verbal_score"],
            s["verbal_max"],
            s["verbal_percentage"],
            s["aptitude_score"],
            s["aptitude_max"],
            s["aptitude_percentage"],
            s["overall_score"],
            s["overall_max"],
            s["overall_percentage"],
            escape_csv_cell(s["assessment_status"]),
            escape_csv_cell(s["psychometric_status"]),
            escape_csv_cell(s["career_status"]),
            escape_csv_cell(s["report_status"]),
            s["report_version"],
            escape_csv_cell(s["published_at"] or "N/A")
        ]
        ws.append(row)

    # Auto-adjust column widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    xlsx_buffer = io.BytesIO()
    wb.save(xlsx_buffer)
    xlsx_buffer.seek(0)
    filename = f"{college.code}_{batch.batch_code if batch else 'All_Batches'}_Students_Directory.xlsx"

    AuditService.log(
        db=db,
        action="STUDENTS_DIRECTORY_EXPORTED_XLSX",
        user=current_user,
        resource="College",
        resource_id=str(college_id),
        details={"rows_count": len(students), "batch_id": batch_id}
    )

    return StreamingResponse(
        xlsx_buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.post("/{college_id}/reports/download-zip")
def download_all_college_reports_zip(
    college_id: int,
    batch_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    verify_college_access(college_id, current_user)
    college = db.query(College).filter(College.id == college_id).first()
    if not college:
        raise HTTPException(status_code=404, detail="College not found")

    batch = None
    if batch_id:
        batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()

    # Only published reports for TPO
    reports_query = db.query(Report).filter(
        Report.college_id == college_id,
        Report.pdf_path.isnot(None)
    )
    if batch_id:
        reports_query = reports_query.filter(Report.batch_id == batch_id)
    if current_user.role == UserRole.TPO:
        reports_query = reports_query.filter(Report.status == ReportStatus.PUBLISHED)
        
    reports = reports_query.all()
    if not reports:
        raise HTTPException(status_code=404, detail="No generated PDF reports found for download.")

    valid_files = []
    missing_files = []
    manifest_rows = [["Student Name", "USN", "College", "Batch Code", "Report Status", "Generated Date", "Report File", "Validation Status"]]

    for idx, rep in enumerate(reports, 1):
        bs = db.query(BatchStudent).filter(
            BatchStudent.batch_id == rep.batch_id,
            BatchStudent.student_id == rep.student_id
        ).first()
        st_name = bs.name if (bs and bs.name) else (rep.student.name if rep.student else "Student")
        st_usn = bs.usn if (bs and bs.usn) else (rep.student.usn if rep.student else f"REP_{rep.id}")
        b_code = rep.batch.batch_code if rep.batch else (batch.batch_code if batch else "BATCH")
        st_status = rep.status.value if rep.status else "UNKNOWN"
        gen_date = rep.generated_at.strftime("%Y-%m-%d %H:%M:%S") if rep.generated_at else "N/A"
        clean_name = f"{idx:02d}_{st_name.replace(' ', '_')}_{st_usn}.pdf"

        res_path = resolve_report_file_path(rep)
        if res_path and res_path.exists() and res_path.stat().st_size > 0:
            valid_files.append((res_path, clean_name))
            manifest_rows.append([st_name, st_usn, college.name, b_code, st_status, gen_date, clean_name, "VERIFIED"])
        else:
            missing_files.append(f"{st_name} ({st_usn})")
            manifest_rows.append([st_name, st_usn, college.name, b_code, st_status, gen_date, clean_name, "MISSING_ON_DISK"])

    if missing_files:
        raise HTTPException(
            status_code=409,
            detail=f"ZIP export blocked: {len(missing_files)} report(s) missing on disk ({', '.join(missing_files[:5])})."
        )

    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        # Write PDF reports
        for f_path, arc_name in valid_files:
            zf.write(f_path, arcname=arc_name)

        # Write CSV manifest
        manifest_buf = io.StringIO()
        csv_writer = csv.writer(manifest_buf)
        csv_writer.writerows(manifest_rows)
        zf.writestr("batch_report_manifest.csv", manifest_buf.getvalue().encode("utf-8"))

    zip_buffer.seek(0)
    if batch:
        zip_filename = f"COL{college.code}_BATCH-{batch.batch_code}_REPORTS.zip"
    else:
        zip_filename = f"{college.code}_All_Student_Reports.zip"
    
    AuditService.log(
        db=db,
        action="COLLEGE_REPORTS_ZIP_DOWNLOADED",
        user=current_user,
        resource="College",
        resource_id=str(college.id),
        details={"report_count": len(reports), "batch_id": batch_id}
    )

    return StreamingResponse(
        zip_buffer,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={zip_filename}"}
    )
