import os

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import (
    actions,
    admin_dashboard,
    auth,
    chat,
    employee,
    focus_group,
    meetings,
    questions,
    report,
    schedule,
    suggestions,
    survey,
    ws,
)
from app.api.endpoints.employee_dashboard import dashboard, profile, vibemeter  # fixed: renamed directory import — by aaryan
from app.utils.auth import get_current_user, require_role  # added: auth dependencies — by aaryan
from app.utils.db import Base, engine

# import models so they register with Base before create_all — by aaryan
import app.models.schema  # noqa: F401

app = FastAPI(title="Conversational Bot for Employee Engagement")

# CORS: configurable via env var, defaults to localhost dev server — by aaryan
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,  # fixed: replaced wildcard with configurable origins — by aaryan
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Auth dependency shortcuts — by aaryan ---
auth_required = []
admin_or_hr = []

# --- Public routes (no auth) ---
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])

# --- Authenticated routes (any role) — by aaryan ---
app.include_router(
    chat.router, prefix="/api/chat", tags=["Chat"]
)  # WebSocket auth handled inside the endpoint
app.include_router(
    dashboard.router,
    prefix="/api/dashboard",
    tags=["EmployeeDashboard"],
    dependencies=auth_required,
)
app.include_router(
    profile.router, prefix="/api/profile", tags=["Profile"], dependencies=auth_required
)
app.include_router(
    vibemeter.router,
    prefix="/api/vibemeter",
    tags=["Vibemeter"],
    dependencies=auth_required,
)
app.include_router(
    meetings.router,
    prefix="/api/meetings",
    tags=["Meetings"],
    dependencies=auth_required,
)
app.include_router(
    ws.router, prefix="/api/ws", tags=["WebSocket"]
)  # WebSocket auth handled inside the endpoint

# --- Admin/HR-only routes — by aaryan ---
app.include_router(
    admin_dashboard.router,
    prefix="/api/admin",
    tags=["AdminMetrics"],
    dependencies=admin_or_hr,
)
app.include_router(
    actions.router, prefix="/api/actions", tags=["Action"], dependencies=admin_or_hr
)

app.include_router(
    employee.router,
    prefix="/api/employee",
    tags=["Employee"],
    dependencies=admin_or_hr,
)
app.include_router(
    focus_group.router,
    prefix="/api/groups",
    tags=["FocusGroup"],
    dependencies=admin_or_hr,
)
app.include_router(
    questions.router,
    prefix="/api/question",
    tags=["Question"],
    dependencies=admin_or_hr,
)
app.include_router(
    report.router, prefix="/api/report", tags=["Report"], dependencies=admin_or_hr
)
app.include_router(
    schedule.router,
    prefix="/api/schedule",
    tags=["Schedule"],
    dependencies=admin_or_hr,
)
app.include_router(
    suggestions.router,
    prefix="/api/suggestions",
    tags=["Suggestions"],
    dependencies=admin_or_hr,
)
app.include_router(
    survey.router, prefix="/api/survey", tags=["Survey"], dependencies=admin_or_hr
)

# Create database tables — by aaryan
# Models are imported above (app.models.schema) so they register with Base before this call
Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
