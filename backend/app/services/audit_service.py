from datetime import datetime, timezone
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from backend.app.models.models import AuditLog, User

class AuditService:
    @staticmethod
    def log(
        db: Session,
        action: str = "AUDIT_EVENT",
        user: Optional[User] = None,
        resource: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        request: Optional[Any] = None,
        **kwargs
    ) -> Optional[AuditLog]:
        try:
            # Handle if user passed as second positional argument
            if isinstance(action, User):
                user = action
                action = kwargs.get("action", "AUDIT_EVENT")
            
            user_id = kwargs.get("user_id", user.id if user else None)
            resource = resource or kwargs.get("target_type")
            resource_id = resource_id or kwargs.get("target_id")
            
            client_ip = ip_address
            if not client_ip and request and hasattr(request, "client") and request.client:
                client_ip = request.client.host
                
            role_val = "SYSTEM"
            if user and hasattr(user, 'role'):
                role_val = user.role.value if hasattr(user.role, 'value') else str(user.role)
                
            entry = AuditLog(
                user_id=user_id,
                role=role_val,
                action=str(action),
                resource=str(resource) if resource else None,
                resource_id=str(resource_id) if resource_id else None,
                details=details or {},
                ip_address=client_ip,
                timestamp=datetime.now(timezone.utc)
            )
            db.add(entry)
            db.commit()
            return entry
        except Exception:
            db.rollback()
            return None

    log_action = log
