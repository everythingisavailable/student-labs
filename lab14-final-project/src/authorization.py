"""Trusted application identity; user/model text cannot set the tenant."""
from dataclasses import dataclass
@dataclass(frozen=True)
class Principal:
    tenant: str = 'tenant-a'
    role: str = 'analyst'

def allowed(principal, owner):
    return principal.role == 'analyst' and principal.tenant == owner
