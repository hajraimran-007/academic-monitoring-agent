
from fastapi import FastAPI
from sqlalchemy import text

from app.database import engine
from app.routes import auth, classes, users, subjects, guardians, attendance,assessments,marks,fees,risk_records,notifications,study_plans,agent_logs

app = FastAPI(title="Academic Monitoring Agent")

app.include_router(auth.router)
app.include_router(classes.router)
app.include_router(users.router)
app.include_router(subjects.router)
app.include_router(guardians.router)
app.include_router(attendance.router)
app.include_router(assessments.router)
app.include_router(marks.router)
app.include_router(fees.router)
app.include_router(risk_records.router)
app.include_router(notifications.router)
app.include_router(study_plans.router)
app.include_router(agent_logs.router)



@app.get("/")
def home():
    return {"message": "Academic Monitoring Agent is running"}


@app.get("/health")
def health():
    with engine.connect() as conn:
        db = conn.execute(text("SELECT current_database()")).scalar()
    return {"status": "ok", "database": db}
