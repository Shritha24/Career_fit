import io
import os
import csv
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from typing import List, Dict, Any, Optional, Tuple
from fastapi import HTTPException
from sqlalchemy.orm import Session

from backend.app.models.models import (
    College, Student, BatchStudent, AssessmentBatch,
    PsychometricResult, User
)
from backend.app.services.psychometric_engine import PsychometricEngine, TRAITS_LIST
from backend.app.services.audit_service import AuditService

CANONICAL_COLUMNS = [
    "USN",
    "Student Name",
    "Communication",
    "Leadership",
    "Teamwork",
    "Problem Solving",
    "Analytical Thinking",
    "Decision Making",
    "Adaptability",
    "Creativity",
    "Time Management",
    "Learning Orientation",
    "Risk Orientation",
    "Work Style",
    "Workplace Behaviour"
]

TRAIT_COLUMNS = CANONICAL_COLUMNS[2:]

# Standard synonym map for auto-detection
COLUMN_SYNONYMS = {
    "usn": "USN",
    "university seat number": "USN",
    "roll no": "USN",
    "roll number": "USN",
    "reg no": "USN",
    "registration number": "USN",
    "student usn": "USN",
    "candidate usn": "USN",
    
    "student name": "Student Name",
    "name": "Student Name",
    "candidate name": "Student Name",
    "full name": "Student Name",
    "student": "Student Name",
    
    "communication": "Communication",
    "comm": "Communication",
    "leadership": "Leadership",
    "teamwork": "Teamwork",
    "team work": "Teamwork",
    "problem solving": "Problem Solving",
    "problem-solving": "Problem Solving",
    "analytical thinking": "Analytical Thinking",
    "analytical-thinking": "Analytical Thinking",
    "analysis": "Analytical Thinking",
    "decision making": "Decision Making",
    "decision-making": "Decision Making",
    "adaptability": "Adaptability",
    "creativity": "Creativity",
    "time management": "Time Management",
    "time-management": "Time Management",
    "learning orientation": "Learning Orientation",
    "learning-orientation": "Learning Orientation",
    "learning agility": "Learning Orientation",
    "risk orientation": "Risk Orientation",
    "risk-orientation": "Risk Orientation",
    "work style": "Work Style",
    "work-style": "Work Style",
    "workplace behaviour": "Workplace Behaviour",
    "workplace behavior": "Workplace Behaviour",
    "workplace-behaviour": "Workplace Behaviour",
    "workplace-behavior": "Workplace Behaviour"
}


def normalize_col_name(raw_name: str) -> str:
    cleaned = str(raw_name).strip().lower().replace("_", " ").replace("-", " ")
    cleaned = " ".join(cleaned.split())
    if cleaned in COLUMN_SYNONYMS:
        return COLUMN_SYNONYMS[cleaned]
    # Check if exact title matches any canonical
    for canon in CANONICAL_COLUMNS:
        if cleaned == canon.lower().replace("-", " "):
            return canon
    return str(raw_name).strip()


class PsychometricImportService:
    @staticmethod
    def generate_template_xlsx() -> bytes:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Psychometric Responses"

        # Styling
        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
        sub_font = Font(name="Arial", size=10, bold=False, color="1E293B")
        center_align = Alignment(horizontal="center", vertical="center")
        left_align = Alignment(horizontal="left", vertical="center")
        thin_border = Border(
            left=Side(style='thin', color='CBD5E1'),
            right=Side(style='thin', color='CBD5E1'),
            top=Side(style='thin', color='CBD5E1'),
            bottom=Side(style='thin', color='CBD5E1')
        )

        ws.append(CANONICAL_COLUMNS)
        for col_idx in range(1, len(CANONICAL_COLUMNS) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = center_align if col_idx > 2 else left_align
            cell.border = thin_border

        # Sample rows for guidance
        sample_rows = [
            ["1YT21CS001", "Sample Student 1", 75, 68, 80, 72, 65, 70, 85, 60, 78, 82, 55, 70, 75],
            ["1YT21CS002", "Sample Student 2", 82, 74, 88, 79, 71, 75, 80, 68, 72, 85, 62, 76, 80]
        ]
        for row in sample_rows:
            ws.append(row)
            curr_row = ws.max_row
            for col_idx in range(1, len(row) + 1):
                c = ws.cell(row=curr_row, column=col_idx)
                c.font = sub_font
                c.alignment = center_align if col_idx > 2 else left_align
                c.border = thin_border

        # Column widths
        for col in ws.columns:
            max_len = max(len(str(cell.value or '')) for cell in col)
            col_letter = openpyxl.utils.get_column_letter(col[0].column)
            ws.column_dimensions[col_letter].width = max(max_len + 4, 14)

        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return buf.getvalue()

    @staticmethod
    def generate_template_csv() -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(CANONICAL_COLUMNS)
        writer.writerow(["1YT21CS001", "Sample Student 1", 75, 68, 80, 72, 65, 70, 85, 60, 78, 82, 55, 70, 75])
        writer.writerow(["1YT21CS002", "Sample Student 2", 82, 74, 88, 79, 71, 75, 80, 68, 72, 85, 62, 76, 80])
        return output.getvalue()

    @staticmethod
    def parse_uploaded_file(contents: bytes, filename: str) -> Tuple[pd.DataFrame, List[str]]:
        sheet_names = []
        is_csv = filename.lower().endswith(".csv")
        if is_csv:
            encodings = ["utf-8-sig", "utf-8", "latin1", "cp1252"]
            df = None
            for enc in encodings:
                try:
                    df = pd.read_csv(io.BytesIO(contents), encoding=enc)
                    break
                except Exception:
                    continue
            if df is None:
                raise HTTPException(status_code=400, detail="Unable to parse CSV file with standard text encodings.")
            sheet_names = ["CSV Data"]
        else:
            try:
                xl = pd.ExcelFile(io.BytesIO(contents))
                sheet_names = xl.sheet_names
                # Default to 'Psychometric Responses' or first sheet
                target_sheet = "Psychometric Responses" if "Psychometric Responses" in sheet_names else sheet_names[0]
                df = pd.read_excel(io.BytesIO(contents), sheet_name=target_sheet)
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Failed to read Excel workbook: {str(e)}")
        return df, sheet_names

    @classmethod
    def validate_psychometric_data(
        cls,
        db: Session,
        batch_id: int,
        df: pd.DataFrame,
        sheet_names: List[str],
        column_mapping: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")

        # Fetch enrolled students in batch strictly (no fallback to college roster)
        batch_students = db.query(Student).join(
            BatchStudent, BatchStudent.student_id == Student.id
        ).filter(BatchStudent.batch_id == batch_id).all()
        if not batch_students:
            return {
                "batch_id": batch_id,
                "batch_name": batch.name,
                "college_name": batch.college.name if batch.college else "",
                "sheet_names": sheet_names,
                "detected_columns": [str(c).strip() for c in df.columns],
                "mapped_columns": {},
                "missing_columns": [],
                "total_rows": len(df),
                "valid_count": 0,
                "invalid_count": len(df),
                "duplicate_count": 0,
                "unmatched_count": len(df),
                "missing_usn_count": 0,
                "existing_count": 0,
                "error": f"No students are enrolled in Batch '{batch.name or batch.id}'. Enforce Student Master enrollment before importing psychometric responses.",
                "valid_rows": [],
                "invalid_rows": [{
                    "row_number": 1,
                    "usn": "N/A",
                    "student_name": "N/A",
                    "reason": f"No students are enrolled in Batch '{batch.name or batch.id}'."
                }],
                "preview_rows": df.head(10).fillna("").to_dict(orient="records")
            }
        
        student_usn_map = {s.usn.strip().upper(): s for s in batch_students}

        # Build column mapping
        raw_columns = [str(c).strip() for c in df.columns]
        effective_map = {}
        for col in raw_columns:
            if column_mapping and col in column_mapping:
                target = column_mapping[col]
            else:
                target = normalize_col_name(col)
            if target in CANONICAL_COLUMNS:
                effective_map[target] = col

        # Check required columns
        missing_columns = []
        if "USN" not in effective_map:
            missing_columns.append("USN")
        for trait in TRAIT_COLUMNS:
            if trait not in effective_map:
                missing_columns.append(trait)

        if missing_columns:
            return {
                "batch_id": batch_id,
                "batch_name": batch.name,
                "college_name": batch.college.name if batch.college else "",
                "sheet_names": sheet_names,
                "detected_columns": raw_columns,
                "mapped_columns": effective_map,
                "missing_columns": missing_columns,
                "total_rows": len(df),
                "valid_count": 0,
                "invalid_count": len(df),
                "duplicate_count": 0,
                "unmatched_count": 0,
                "missing_usn_count": 0,
                "existing_count": 0,
                "error": f"Uploaded file is missing required columns: {', '.join(missing_columns)}",
                "valid_rows": [],
                "invalid_rows": [{
                    "row_number": 1,
                    "usn": "N/A",
                    "student_name": "N/A",
                    "reason": f"Missing required column headers: {', '.join(missing_columns)}"
                }],
                "preview_rows": df.head(10).fillna("").to_dict(orient="records")
            }

        usn_col = effective_map["USN"]
        name_col = effective_map.get("Student Name")

        seen_usns = set()
        duplicate_usns = set()
        unmatched_usns = set()
        missing_usn_count = 0
        valid_rows = []
        invalid_rows = []
        name_mismatches = []

        for idx, row in df.iterrows():
            row_num = idx + 2  # 1-indexed Excel row (header is row 1)
            raw_usn = row.get(usn_col)

            # Check USN presence
            if pd.isna(raw_usn) or str(raw_usn).strip() == "" or str(raw_usn).strip().lower() == "nan":
                missing_usn_count += 1
                invalid_rows.append({
                    "row_number": row_num,
                    "usn": "",
                    "student_name": str(row.get(name_col, "")) if name_col else "",
                    "reason": "Missing or blank USN in row"
                })
                continue

            clean_usn = str(raw_usn).strip().upper()
            student_name = str(row.get(name_col, "")).strip() if name_col and not pd.isna(row.get(name_col)) else ""

            # Check duplicate USN in uploaded file
            if clean_usn in seen_usns:
                duplicate_usns.add(clean_usn)
                invalid_rows.append({
                    "row_number": row_num,
                    "usn": clean_usn,
                    "student_name": student_name,
                    "reason": f"Duplicate USN '{clean_usn}' found in uploaded file"
                })
                continue
            seen_usns.add(clean_usn)

            # Check matching student identity in batch
            student = student_usn_map.get(clean_usn)
            if not student:
                unmatched_usns.add(clean_usn)
                invalid_rows.append({
                    "row_number": row_num,
                    "usn": clean_usn,
                    "student_name": student_name,
                    "reason": f"USN '{clean_usn}' is not enrolled in Batch {batch.name or batch.id}"
                })
                continue

            # Check all 13 trait scores
            trait_scores = {}
            trait_error = None
            for trait in TRAIT_COLUMNS:
                col_name = effective_map[trait]
                val = row.get(col_name)

                # Strict validation: NO SILENT ZERO COERCION
                if pd.isna(val) or val is None or str(val).strip() == "" or str(val).strip().lower() == "nan":
                    trait_error = f"Missing score for '{trait}'. Blank values are not allowed."
                    break

                try:
                    num_val = float(val)
                except (ValueError, TypeError):
                    trait_error = f"Non-numeric score '{val}' for trait '{trait}'."
                    break

                if num_val < 0.0 or num_val > 100.0:
                    trait_error = f"Score {num_val} for trait '{trait}' is outside permitted range [0, 100]."
                    break

                trait_scores[trait] = round(num_val, 1)

            if trait_error:
                invalid_rows.append({
                    "row_number": row_num,
                    "usn": clean_usn,
                    "student_name": student.name or student_name,
                    "reason": trait_error
                })
                continue

            name_mismatch = bool(student_name and student.name and student_name.strip().lower() != student.name.strip().lower())
            if name_mismatch:
                name_mismatches.append({
                    "row_number": row_num,
                    "usn": clean_usn,
                    "file_name": student_name,
                    "db_name": student.name
                })

            valid_rows.append({
                "row_number": row_num,
                "student_id": student.id,
                "usn": student.usn,
                "student_name": student.name,
                "file_student_name": student_name,
                "name_mismatch": name_mismatch,
                "trait_scores": trait_scores
            })

        # Check existing psychometric records in batch for overwrite detection
        valid_student_ids = [r["student_id"] for r in valid_rows]
        existing_count = 0
        if valid_student_ids:
            existing_count = db.query(PsychometricResult.student_id).filter(
                PsychometricResult.batch_id == batch_id,
                PsychometricResult.student_id.in_(valid_student_ids)
            ).count()

        preview_rows = df.head(10).fillna("").to_dict(orient="records")

        return {
            "batch_id": batch_id,
            "batch_name": batch.name,
            "college_name": batch.college.name if batch.college else "",
            "sheet_names": sheet_names,
            "detected_columns": raw_columns,
            "mapped_columns": effective_map,
            "missing_columns": [],
            "total_rows": len(df),
            "valid_count": len(valid_rows),
            "invalid_count": len(invalid_rows),
            "duplicate_count": len(duplicate_usns),
            "unmatched_count": len(unmatched_usns),
            "missing_usn_count": missing_usn_count,
            "name_mismatch_count": len(name_mismatches),
            "name_mismatches": name_mismatches[:15],
            "existing_count": existing_count,
            "valid_rows": valid_rows,
            "invalid_rows": invalid_rows,
            "valid_samples": valid_rows[:10],
            "invalid_samples": invalid_rows[:15],
            "preview_rows": preview_rows
        }

    @classmethod
    def execute_psychometric_import(
        cls,
        db: Session,
        batch_id: int,
        df: pd.DataFrame,
        sheet_names: List[str],
        replace_existing: bool,
        user: User,
        column_mapping: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        validation = cls.validate_psychometric_data(
            db=db,
            batch_id=batch_id,
            df=df,
            sheet_names=sheet_names,
            column_mapping=column_mapping
        )

        if validation.get("error"):
            raise HTTPException(
                status_code=400,
                detail=validation["error"]
            )

        invalid_count = validation.get("invalid_count", 0)
        if invalid_count > 0:
            first_err = validation["invalid_rows"][0] if validation.get("invalid_rows") else {}
            first_err_desc = f"Row {first_err.get('row_number', 'N/A')} (USN: '{first_err.get('usn', '')}'): {first_err.get('reason', 'Validation error')}"
            raise HTTPException(
                status_code=400,
                detail=f"Psychometric import rejected: file contains {invalid_count} invalid rows out of {validation['total_rows']}. Sample failure: {first_err_desc}. All records must be strictly valid before importing."
            )

        valid_rows = validation["valid_rows"]
        existing_count = validation["existing_count"]
        total_rows = validation["total_rows"]

        if len(valid_rows) == 0:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot import file: 0 valid records found out of {total_rows} rows. Please review and resolve validation errors."
            )

        if existing_count > 0 and not replace_existing:
            raise HTTPException(
                status_code=409,
                detail=f"Batch {batch_id} already contains psychometric evaluation results for {existing_count} students. Confirmation is required to update existing records."
            )

        batch = db.query(AssessmentBatch).filter(AssessmentBatch.id == batch_id).first()
        if not batch:
            raise HTTPException(status_code=404, detail="Batch not found")

        # Save results strictly scoped to this batch and college
        imported_count = 0
        for rec in valid_rows:
            st_id = rec["student_id"]
            scores = rec["trait_scores"]
            PsychometricEngine.score_trait_matrix(
                db=db,
                batch_id=batch.id,
                student_id=st_id,
                trait_scores_dict=scores,
                college_id=batch.college_id
            )
            imported_count += 1

        db.commit()

        # Audit log entry
        AuditService.log(
            db=db,
            action="PSYCHOMETRIC_IMPORT_EXECUTED",
            user=user,
            resource="AssessmentBatch",
            resource_id=str(batch.id),
            details={
                "batch_id": batch.id,
                "college_id": batch.college_id,
                "total_rows": total_rows,
                "imported_count": imported_count,
                "replaced_existing": replace_existing,
                "existing_overwritten": existing_count if replace_existing else 0,
                "invalid_skipped": validation["invalid_count"]
            }
        )

        return {
            "success": True,
            "batch_id": batch.id,
            "batch_name": batch.name,
            "college_id": batch.college_id,
            "total_rows": total_rows,
            "imported_count": imported_count,
            "updated_count": existing_count if replace_existing else 0,
            "invalid_count": validation["invalid_count"],
            "message": f"Successfully imported psychometric results for {imported_count} students into Batch {batch.name or batch.id}."
        }

    @staticmethod
    def generate_rejected_rows_csv(invalid_rows: List[Dict[str, Any]]) -> str:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Row Number", "USN", "Student Name", "Rejection Reason"])
        for err in invalid_rows:
            writer.writerow([
                err.get("row_number", "N/A"),
                err.get("usn", ""),
                err.get("student_name", ""),
                err.get("reason", "Validation failure")
            ])
        return output.getvalue()
