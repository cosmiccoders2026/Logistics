"""Business logic for distribution hubs with strict branch isolation."""

from typing import Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.authorization import record_security_audit_event
from app.core.dependencies import AuthenticatedContext, resolve_authorized_branch_id
from app.core.enums import HubType
from app.models.network import Hub
from app.modules.hubs.repository import HubRepository
from app.modules.hubs.schemas import HubCreate, HubListResponse, HubResponse, HubUpdate


def _to_response(hub: Hub, branch_name: Optional[str] = None) -> HubResponse:
    hub_type_val = hub.hub_type if isinstance(hub.hub_type, HubType) else HubType(hub.hub_type)
    return HubResponse(
        id=hub.id,
        branch_id=hub.branch_id,
        branch_name=branch_name,
        code=hub.code,
        name=hub.name,
        district=hub.district,
        hub_type=hub_type_val,
        dock_bays=hub.dock_bays,
        storage_weight_kg=hub.storage_weight_kg,
        storage_volume_cbm=hub.storage_volume_cbm,
        latitude=hub.latitude,
        longitude=hub.longitude,
        is_active=hub.is_active,
        created_at=hub.created_at,
        updated_at=hub.updated_at,
    )


class HubService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = HubRepository(db)

    def create_hub(self, payload: HubCreate, context: AuthenticatedContext) -> HubResponse:
        target_branch_id = resolve_authorized_branch_id(context, payload.branch_id)
        if target_branch_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="branch_id is required when creating a hub.",
            )

        branch = self.repo.get_branch_by_id(target_branch_id)
        if branch is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")

        code = payload.code.strip().upper()
        if self.repo.get_by_code(code) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A hub with this code already exists.",
            )

        hub = Hub(
            branch_id=target_branch_id,
            code=code,
            name=payload.name.strip(),
            district=payload.district.strip(),
            hub_type=payload.hub_type,
            dock_bays=payload.dock_bays,
            storage_weight_kg=payload.storage_weight_kg,
            storage_volume_cbm=payload.storage_volume_cbm,
            latitude=payload.latitude,
            longitude=payload.longitude,
            is_active=True,
        )
        self.repo.create(hub)
        self.db.commit()
        self.db.refresh(hub)
        return _to_response(hub, branch_name=branch.name)

    def list_hubs(
        self,
        context: AuthenticatedContext,
        requested_branch_id: Optional[UUID] = None,
        district: Optional[str] = None,
        hub_type: Optional[HubType] = None,
        is_active: Optional[bool] = None,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 25,
    ) -> HubListResponse:
        effective_branch = resolve_authorized_branch_id(context, requested_branch_id)
        items, total = self.repo.list_hubs(
            branch_id=effective_branch,
            district=district,
            hub_type=hub_type,
            is_active=is_active,
            search=search,
            page=page,
            page_size=page_size,
        )
        branch_names = self.repo.get_branch_names([h.branch_id for h in items])
        return HubListResponse(
            items=[_to_response(h, branch_names.get(h.branch_id)) for h in items],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_hub(self, hub_id: UUID, context: AuthenticatedContext) -> HubResponse:
        hub = self.repo.get_by_id(hub_id)
        if hub is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hub not found.")
        resolve_authorized_branch_id(context, hub.branch_id)
        branch_names = self.repo.get_branch_names([hub.branch_id])
        return _to_response(hub, branch_names.get(hub.branch_id))

    def update_hub(self, hub_id: UUID, payload: HubUpdate, context: AuthenticatedContext) -> HubResponse:
        hub = self.repo.get_by_id(hub_id)
        if hub is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hub not found.")
        resolve_authorized_branch_id(context, hub.branch_id)

        if payload.branch_id is not None and payload.branch_id != hub.branch_id:
            if not context.is_super_admin:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cannot transfer hubs outside your authorized branch.",
                )
            if self.repo.get_branch_by_id(payload.branch_id) is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Branch not found.")
            prev_branch = hub.branch_id
            hub.branch_id = payload.branch_id
            record_security_audit_event(
                self.db,
                event_type="HUB_BRANCH_TRANSFERRED",
                outcome="SUCCESS",
                actor_user_id=context.user_id,
                reason=f"hub={hub.id};from={prev_branch};to={payload.branch_id}",
            )

        if payload.name is not None:
            hub.name = payload.name.strip()
        if payload.district is not None:
            hub.district = payload.district.strip()
        if payload.hub_type is not None:
            hub.hub_type = payload.hub_type
        if payload.dock_bays is not None:
            hub.dock_bays = payload.dock_bays
        if payload.storage_weight_kg is not None:
            hub.storage_weight_kg = payload.storage_weight_kg
        if payload.storage_volume_cbm is not None:
            hub.storage_volume_cbm = payload.storage_volume_cbm
        if payload.latitude is not None:
            hub.latitude = payload.latitude
        if payload.longitude is not None:
            hub.longitude = payload.longitude
        if payload.is_active is not None:
            hub.is_active = payload.is_active

        self.db.commit()
        self.db.refresh(hub)
        branch_names = self.repo.get_branch_names([hub.branch_id])
        return _to_response(hub, branch_names.get(hub.branch_id))

    def deactivate_hub(self, hub_id: UUID, context: AuthenticatedContext) -> HubResponse:
        return self.update_hub(hub_id, HubUpdate(is_active=False), context)
