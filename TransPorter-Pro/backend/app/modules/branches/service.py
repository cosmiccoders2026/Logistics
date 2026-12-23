"""Branch management business logic with strict branch-level authorization."""

from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.authorization import record_security_audit_event
from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.enums import BranchStatus
from app.models.identity import Branch
from app.modules.branches.repository import BranchRepository
from app.modules.branches.schemas import (
    BranchCreate,
    BranchListResponse,
    BranchPerformanceResponse,
    BranchResponse,
    BranchUpdate,
)


def _to_response(branch: Branch) -> BranchResponse:
    st = branch.status if isinstance(branch.status, BranchStatus) else BranchStatus(branch.status)
    return BranchResponse(
        id=branch.id,
        code=branch.code,
        name=branch.name,
        region=branch.region,
        address=branch.address,
        phone=branch.phone,
        email=branch.email,
        status=st,
        created_at=branch.created_at,
        updated_at=branch.updated_at,
    )


class BranchService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = BranchRepository(db)

    def create_branch(self, payload: BranchCreate, context: AuthenticatedContext | None = None) -> BranchResponse:
        code = payload.code.strip().upper()
        name = payload.name.strip()
        if self.repo.get_by_code_or_name(code, name) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Branch code or name already exists.",
            )
        branch = Branch(
            code=code,
            name=name,
            region=payload.region.strip(),
            address=payload.address.strip(),
            phone=payload.phone,
            email=str(payload.email) if payload.email else None,
            status=BranchStatus.ACTIVE,
        )
        self.repo.create(branch)
        record_security_audit_event(
            self.db,
            event_type="BRANCH_CREATED",
            outcome="SUCCESS",
            actor_user_id=context.user_id if context else None,
            reason=f"branch={code}",
        )
        self.db.commit()
        self.db.refresh(branch)
        return _to_response(branch)

    def list_branches(self, context: AuthenticatedContext) -> BranchListResponse:
        scoped_id = resolve_authorized_branch_id(context, None)
        branches = self.repo.list_branches(scoped_branch_id=scoped_id)
        return BranchListResponse(items=[_to_response(b) for b in branches], total=len(branches))

    def get_branch(self, branch_id: UUID, context: AuthenticatedContext) -> BranchResponse:
        resolve_authorized_branch_id(context, branch_id)
        branch = self.repo.get_by_id(branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
        return _to_response(branch)

    def update_branch(
        self,
        branch_id: UUID,
        payload: BranchUpdate,
        context: AuthenticatedContext | None = None,
    ) -> BranchResponse:
        branch = self.repo.get_by_id(branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")

        if payload.name is not None:
            new_name = payload.name.strip()
            existing = self.repo.get_by_code_or_name("", new_name)
            if existing is not None and existing.id != branch.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Branch name already exists.",
                )
            branch.name = new_name
        if payload.region is not None:
            branch.region = payload.region.strip()
        if payload.address is not None:
            branch.address = payload.address.strip()
        if payload.phone is not None:
            branch.phone = payload.phone
        if payload.email is not None:
            branch.email = str(payload.email)
        if payload.status is not None:
            branch.status = payload.status

        event_type = "BRANCH_DEACTIVATED" if payload.status == BranchStatus.INACTIVE else "BRANCH_UPDATED"
        record_security_audit_event(
            self.db,
            event_type=event_type,
            outcome="SUCCESS",
            actor_user_id=context.user_id if context else None,
            reason=f"branch={branch.code}",
        )
        self.db.commit()
        self.db.refresh(branch)
        return _to_response(branch)

    def deactivate_branch(self, branch_id: UUID, context: AuthenticatedContext | None = None) -> BranchResponse:
        return self.update_branch(branch_id, BranchUpdate(status=BranchStatus.INACTIVE), context)

    def get_branch_performance(
        self,
        branch_id: UUID,
        context: AuthenticatedContext,
    ) -> BranchPerformanceResponse:
        resolve_authorized_branch_id(context, branch_id)
        branch = self.repo.get_by_id(branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
        metrics = self.repo.get_performance_aggregates(branch_id)
        return BranchPerformanceResponse(
            branch_id=branch.id,
            branch_code=branch.code,
            branch_name=branch.name,
            **metrics,
        )
