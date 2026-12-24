"""Centralized ADMIN/SA role-management policy.

ADMIN operasyonel rol ve kullanıcı yönetimini yürütür; SA kritik ekranları
izler fakat bu policy üzerinden herhangi bir güvenlik mutasyonu yapamaz.
"""

from __future__ import annotations

SYSTEM_ROLES = frozenset({"SA", "ADMIN"})
SA_ROLE = "SA"
ADMIN_ROLE = "ADMIN"


def normalize_role(value) -> str:
    return str(value or "").strip().upper().replace("-", "_").replace(" ", "_")


def is_sa_role(value) -> bool:
    return normalize_role(value) == SA_ROLE


def is_system_role(value) -> bool:
    return normalize_role(value) in SYSTEM_ROLES


def can_manage_target(actor_role, target_role) -> bool:
    """SA manages all users; ADMIN cannot manage SA/ADMIN accounts."""
    actor = normalize_role(actor_role)
    target = normalize_role(target_role)
    return actor == SA_ROLE or (actor == ADMIN_ROLE and target not in SYSTEM_ROLES)


def can_assign_role(actor_role, new_role, target_current_role=None) -> bool:
    actor = normalize_role(actor_role)
    new = normalize_role(new_role)
    current = normalize_role(target_current_role)
    if actor == SA_ROLE:
        return new in {"SA", "ADMIN", "MANAGER", "USER"} and current != SA_ROLE or new == SA_ROLE
    if actor == ADMIN_ROLE:
        return new not in SYSTEM_ROLES and current not in SYSTEM_ROLES
    return False


def can_change_role_definition(actor_role, old_role, new_role=None) -> bool:
    actor = normalize_role(actor_role)
    old = normalize_role(old_role)
    new = normalize_role(new_role) if new_role is not None else old
    # Sistem hesaplarının rolleri hiçbir aktör tarafından bu akıştan
    # değiştirilemez. Operasyonel rol tanımları ADMIN tarafından yönetilir.
    if actor != ADMIN_ROLE:
        return False
    return old not in SYSTEM_ROLES and new not in SYSTEM_ROLES
