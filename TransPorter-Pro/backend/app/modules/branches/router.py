"""API v1 routes for branch management and branch performance metrics."""

from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import (
    AuthenticatedContext,
    get_current_context,
    get_db,
    require_roles,
)
from app.core.enums import RoleName
from app.modules.branches.schemas import (
    BranchCreate,
    BranchListResponse,
    BranchPerformanceResponse,
    BranchResponse,
    BranchUpdate,
)
from app.modules.branches.service import BranchService

router = APIRouter(prefix="/branches", tags=["Branches"])


@router.post("", response_model=BranchResponse, status_code=status.HTTP_201_CREATED)
def create_branch(
    payload: BranchCreate,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN])),
    db: Session = Depends(get_db),
) -> BranchResponse:
    return BranchService(db).create_branch(payload, context)


@router.get("", response_model=BranchListResponse, status_code=status.HTTP_200_OK)
def list_branches(
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> BranchListResponse:
    return BranchService(db).list_branches(context)


@router.get("/{branch_id}", response_model=BranchResponse, status_code=status.HTTP_200_OK)
def get_branch(
    branch_id: UUID,
    context: AuthenticatedContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> BranchResponse:
    return BranchService(db).get_branch(branch_id, context)


@router.patch("/{branch_id}", response_model=BranchResponse, status_code=status.HTTP_200_OK)
def update_branch(
    branch_id: UUID,
    payload: BranchUpdate,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN])),
    db: Session = Depends(get_db),
) -> BranchResponse:
    return BranchService(db).update_branch(branch_id, payload, context)


@router.delete("/{branch_id}", response_model=BranchResponse, status_code=status.HTTP_200_OK)
def deactivate_branch(
    branch_id: UUID,
    context: AuthenticatedContext = Depends(require_roles([RoleName.SUPER_ADMIN])),
    db: Session = Depends(get_db),
) -> BranchResponse:
    """Safely deactivate a branch without deleting linked historical records."""
    return BranchService(db).deactivate_branch(branch_id, context)


@router.get(
    "/{branch_id}/performance",
    response_model=BranchPerformanceResponse,
    status_code=status.HTTP_200_OK,
)
def get_branch_performance(
    branch_id: UUID,
    context: AuthenticatedContext = Depends(
        require_roles([RoleName.SUPER_ADMIN, RoleName.BRANCH_MANAGER, RoleName.OPERATIONS_EMPLOYEE])
    ),
    db: Session = Depends(get_db),
) -> BranchPerformanceResponse:
    return BranchService(db).get_branch_performance(branch_id, context)
