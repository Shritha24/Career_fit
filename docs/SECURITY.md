# Security Architecture & Data Protection

## 1. Core Security Tenets

### A. Strict Multi-Tenant Data Isolation
- **College Isolation**: College TPOs are constrained by database query guards enforcing `WHERE college_id = :authenticated_college_id`. Cross-college data access attempts immediately return `HTTP 403 Forbidden`.
- **Student Isolation**: Students can access strictly their own assessment records and reports.

### B. Credential Management & Password Security
- Passwords are never stored in plaintext. They are salted and hashed using `bcrypt` (work factor 12).
- AI provider API keys remain server-side in `.env` and are never committed to version control or transmitted to the client. Frontends only display masked safe fingerprints.

### C. Role-Based Access Control (RBAC)
- Three distinct roles: `admin`, `tpo`, `student`.
- Route protection is validated cryptographically via signed JWT tokens (HS256) on every incoming API request.

### D. File Upload Safeguards
- File extensions are strictly restricted (`.pdf`, `.docx`, `.csv`, `.xlsx`).
- Size limits (15MB maximum) are enforced before memory allocation.
- In-memory parsing avoids arbitrary script execution.

### E. Transactional Audit Logging
- Critical actions (Logins, College creation, Student batch uploads, Report generation, Status approvals, Downloads) are recorded in the `audit_logs` table with user IDs, timestamps, and network IPs.
