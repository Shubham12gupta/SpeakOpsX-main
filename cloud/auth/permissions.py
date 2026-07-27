"""
SpeakOpsX V5 — Cloud RBAC Permissions
"""

from enum import Enum
from typing import List, Dict


class CloudRole(str, Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"
    VIEWER = "viewer"


class Plan(str, Enum):
    FREE = "free"
    PRO = "pro"
    ENTERPRISE = "enterprise"


PLAN_LIMITS = {
    Plan.FREE: {
        "max_users": 1,
        "max_clusters": 1,
        "audit_retention": 7,
        "connectors": ["kubernetes"],
        "voice_commands": 50,
    },
    Plan.PRO: {
        "max_users": 10,
        "max_clusters": 5,
        "audit_retention": 90,
        "connectors": ["kubernetes", "jenkins", "argocd", "grafana"],
        "voice_commands": 500,
    },
    Plan.ENTERPRISE: {
        "max_users": -1,
        "max_clusters": -1,
        "audit_retention": 365,
        "connectors": ["*"],
        "voice_commands": -1,
    },
}

ROLE_PERMISSIONS = {
    CloudRole.OWNER: [
        "billing.manage",
        "team.manage",
        "cluster.manage",
        "config.write",
        "config.read",
        "execute.write",
        "execute.read",
        "audit.read",
        "plugin.manage",
    ],
    CloudRole.ADMIN: [
        "team.manage",
        "cluster.manage",
        "config.write",
        "config.read",
        "execute.write",
        "execute.read",
        "audit.read",
        "plugin.manage",
    ],
    CloudRole.MEMBER: [
        "config.read",
        "execute.write",
        "execute.read",
        "audit.read",
    ],
    CloudRole.VIEWER: [
        "config.read",
        "execute.read",
        "audit.read",
    ],
}


def has_permission(role: CloudRole, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, [])


def get_plan_limit(plan: Plan, key: str):
    return PLAN_LIMITS.get(plan, {}).get(key)


def can_add_user(plan: Plan, current_users: int) -> bool:
    limit = get_plan_limit(plan, "max_users")
    return limit == -1 or current_users < limit


def can_add_cluster(plan: Plan, current_clusters: int) -> bool:
    limit = get_plan_limit(plan, "max_clusters")
    return limit == -1 or current_clusters < limit
