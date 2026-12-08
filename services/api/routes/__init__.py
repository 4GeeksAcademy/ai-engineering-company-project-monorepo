from .auth import router as auth_router
from .incidents import router as incidents_router
from .incident_manager import router as incident_manager_router
from .inventory import router as inventory_router
from .suppliers import router as suppliers_router
from .telemetry import router as telemetry_router
from .reporting import router as reporting_router
from .tasks import router as tasks_router
from .users import profiles_router, users_router
from .knowledge import router as knowledge_router
from .agent import router as agent_router

__all__ = ["auth_router", "incidents_router", "incident_manager_router", "inventory_router",
           "profiles_router", "suppliers_router", "telemetry_router", "reporting_router", "tasks_router", "users_router", "knowledge_router", "agent_router"]
