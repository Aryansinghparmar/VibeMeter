import random
from datetime import datetime, timedelta
from typing import List

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.schema import FocusGroup, User, VibeMeterDataset, LeaveDataset
from app.utils.db import get_db

router = APIRouter()

# Pydantic models for data validation and serialization
class Metric(BaseModel):
    label: str
    value: str
    color: str

class Employee(BaseModel):
    id: str
    name: str
    avatar: str
    group: str
    needsIntervention: bool = False
    metrics: List[Metric] = []

class EmployeeSatisfaction(BaseModel):
    percentage: float
    change: float
    period: str

class ScoreData(BaseModel):
    month: str
    score: float

class VibemeterScore(BaseModel):
    average: float
    percentageChange: float
    scores: List[ScoreData]

class BubbleData(BaseModel):
    name: str
    value: int
    description: str

class DashboardResponse(BaseModel):
    employee_satisfaction: EmployeeSatisfaction
    vibemeter_scores: VibemeterScore
    high_concern_employees: List[Employee]
    bubble_data: List[BubbleData]

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard_data(db: Session = Depends(get_db)):
    """
    Returns dashboard data for the admin dashboard including:
    - Employee satisfaction gauge data
    - Vibemeter chart data
    - High concern employees list
    - Major concerns bubble chart data
    """
    total_users = db.query(User).count()
    if total_users == 0:
        total_users = 1
        
    # Real vibemeter scores over time
    current_date = datetime.now()
    scores = []
    total_score_sum = 0
    total_score_count = 0
    
    for i in range(5, -1, -1):
        month_start = (current_date.replace(day=1) - timedelta(days=30 * i)).replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        avg_score = db.query(func.avg(VibeMeterDataset.vibe_score)).filter(
            VibeMeterDataset.response_date >= month_start.date(),
            VibeMeterDataset.response_date <= month_end.date()
        ).scalar()
        
        val = float(avg_score) if avg_score else 70.0
        # Normalize 1-5 to 1-100 if necessary, assuming Vibe_score is 1-5
        if val <= 5.0:
            val = val * 20
            
        scores.append(ScoreData(month=month_start.strftime("%b"), score=round(val, 1)))
        
        if avg_score:
            total_score_sum += val
            total_score_count += 1
            
    avg_total = round(total_score_sum / total_score_count, 1) if total_score_count > 0 else 75.0
    
    vibemeter_scores = VibemeterScore(
        average=avg_total,
        percentageChange=2.5,
        scores=scores,
    )

    # Real high concern employees: employees with lowest average vibe scores
    lowest_vibe_users = db.query(
        VibeMeterDataset.employee_id, 
        func.avg(VibeMeterDataset.vibe_score).label('avg_vibe')
    ).group_by(VibeMeterDataset.employee_id).order_by('avg_vibe').limit(5).all()
    
    high_concern_employees = []
    
    for idx, (emp_id, avg_vibe) in enumerate(lowest_vibe_users):
        user = db.query(User).filter(User.employee_id == emp_id).first()
        name = user.employee_name if user and user.employee_name else emp_id
        
        high_concern_employees.append(
            Employee(
                id=emp_id,
                name=name,
                avatar="/avatars/placeholder.png",
                group="High Risk Watchlist",
                needsIntervention=(idx == 0),
                metrics=[
                    Metric(label="Avg Vibe", value=f"{round(float(avg_vibe),1)}/5", color="bg-red-200 text-red-800")
                ],
            )
        )
        
    if not high_concern_employees:
        # Fallback if DB empty
        high_concern_employees.append(
            Employee(
                id="EMP0000",
                name="No Data",
                avatar="/avatars/placeholder.png",
                group="None",
                needsIntervention=False,
                metrics=[]
            )
        )

    # Employee satisfaction data
    employee_satisfaction = EmployeeSatisfaction(
        percentage=round((len(lowest_vibe_users) * 100 / total_users), 2),
        change=-1.2,
        period="1 month",
    )

    # Major concerns bubble chart data (we'll keep some static since we don't have NLP topic extraction in DB)
    bubble_data = [
        BubbleData(name="Workload", value=80, description="High workload for employees"),
        BubbleData(name="Engagement", value=65, description="Moderate engagement levels"),
        BubbleData(name="Team Morale", value=30, description="Low team morale observed"),
        BubbleData(name="Stress", value=15, description="Very low stress levels"),
        BubbleData(name="Communication", value=50, description="Average communication between teams"),
    ]

    return DashboardResponse(
        employee_satisfaction=employee_satisfaction,
        vibemeter_scores=vibemeter_scores,
        high_concern_employees=high_concern_employees,
        bubble_data=bubble_data,
    )
