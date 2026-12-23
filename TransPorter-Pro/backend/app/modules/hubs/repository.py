"""SQLAlchemy repository for branch-scoped distribution hubs."""

from typing import Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.enums import HubType
from app.models.identity import Branch
from app.models.network import Hub


def _escape_like(term: str) -> str:
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class HubRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, hub_id: UUID) -> Optional[Hub]:
        return self.db.execute(select(Hub).where(Hub.id == hub_id)).scalar_one_or_none()

    def get_by_code(self, code: str) -> Optional[Hub]:
        return self.db.execute(select(Hub).where(Hub.code == code.upper())).scalar_one_or_none()

    def get_branch_by_id(self, branch_id: UUID) -> Optional[Branch]:
        return self.db.execute(select(Branch).where(Branch.id == branch_id)).scalar_one_or_none()

    def get_branch_names(self, branch_ids: List[UUID]) -> Dict[UUID, str]:
        if not branch_ids:
            return {}
        rows = self.db.execute(
            select(Branch.id, Branch.name).where(Branch.id.in_(set(branch_ids)))
        ).all()
        return {row[0]: row[1] for row in rows}

    def list_hubs(
        self,
        branch_id: Optional[UUID] = None,
        district: Optional[str] = None,
        hub_type: Optional[HubType] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> Tuple[List[Hub], int]:
        stmt = select(Hub)
        count_stmt = select(func.count(Hub.id))

        filters = []
        if branch_id is not None:
            filters.append(Hub.branch_id == branch_id)
        if district is not None and district.strip():
            escaped = _escape_like(district.strip())
            filters.append(Hub.district.ilike(f"%{escaped}%", escape="\\"))
        if hub_type is not None:
            filters.append(Hub.hub_type == hub_type)
        if is_active is not None:
            filters.append(Hub.is_active.is_(is_active))
        if search is not None and search.strip():
            pattern = f"%{_escape_like(search.strip())}%"
            filters.append(
                or_(
                    Hub.code.ilike(pattern, escape="\\"),
                    Hub.name.ilike(pattern, escape="\\"),
                    Hub.district.ilike(pattern, escape="\\"),
                )
            )

        if filters:
            stmt = stmt.where(*filters)
            count_stmt = count_stmt.where(*filters)

        total = int(self.db.execute(count_stmt).scalar_one())
        offset = (page - 1) * page_size
        items = list(
            self.db.execute(stmt.order_by(Hub.name.asc()).offset(offset).limit(page_size)).scalars().all()
        )
        return items, total

    def create(self, hub: Hub) -> Hub:
        self.db.add(hub)
        self.db.flush()
        return hub
