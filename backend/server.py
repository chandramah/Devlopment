from fastapi import FastAPI, APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict, EmailStr, validator
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt
from enum import Enum
from security_middleware import (
    SecurityMiddleware, 
    RateLimitMiddleware, 
    sanitize_string,
    validate_password_strength
)

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Security
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'your-secret-key-change-in-production')
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 480

security = HTTPBearer()

# Create the main app
app = FastAPI(title="Employee Management System", version="1.0.0")

# Add security middleware
app.add_middleware(SecurityMiddleware)
app.add_middleware(RateLimitMiddleware, max_requests=200, window_seconds=60)

api_router = APIRouter(prefix="/api")

# Enums
class UserRole(str, Enum):
    ADMIN = "admin"
    HR = "hr"
    MANAGER = "manager"
    EMPLOYEE = "employee"

class AttendanceStatus(str, Enum):
    CHECKED_IN = "checked_in"
    CHECKED_OUT = "checked_out"

class LeaveStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

# Models
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: EmailStr
    full_name: str
    role: UserRole
    department_id: Optional[str] = None
    manager_id: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    is_active: bool = True
    
    @validator('full_name', 'position')
    def sanitize_text_fields(cls, v):
        if v:
            return sanitize_string(v)
        return v

class UserInDB(User):
    hashed_password: str

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    role: UserRole
    department_id: Optional[str] = None
    manager_id: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None
    
    @validator('full_name', 'position')
    def sanitize_text_fields(cls, v):
        if v:
            return sanitize_string(v)
        return v
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    role: Optional[UserRole] = None
    department_id: Optional[str] = None
    manager_id: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None
    is_active: Optional[bool] = None
    
    @validator('full_name', 'position')
    def sanitize_text_fields(cls, v):
        if v:
            return sanitize_string(v)
        return v

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user: User

class Department(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    @validator('name', 'description')
    def sanitize_text_fields(cls, v):
        if v:
            return sanitize_string(v)
        return v

class DepartmentCreate(BaseModel):
    name: str
    description: Optional[str] = None
    
    @validator('name', 'description')
    def sanitize_text_fields(cls, v):
        if v:
            return sanitize_string(v)
        return v

class Attendance(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    check_in: datetime
    check_out: Optional[datetime] = None
    work_hours: Optional[float] = None
    status: AttendanceStatus
    date: str

class AttendanceCreate(BaseModel):
    user_id: str

class Leave(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    start_date: str
    end_date: str
    reason: str
    status: LeaveStatus = LeaveStatus.PENDING
    approved_by: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    
    @validator('reason')
    def sanitize_reason(cls, v):
        return sanitize_string(v)

class LeaveCreate(BaseModel):
    start_date: str
    end_date: str
    reason: str
    
    @validator('reason')
    def sanitize_reason(cls, v):
        return sanitize_string(v)

class LeaveUpdate(BaseModel):
    status: LeaveStatus

# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> User:
    try:
        token = credentials.credentials
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0})
    if user_doc is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    return User(**user_doc)

def require_role(allowed_roles: List[UserRole]):
    async def role_checker(current_user: User = Depends(get_current_user)):
        if current_user.role not in allowed_roles:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return current_user
    return role_checker

# Auth Routes
@api_router.post("/auth/register", response_model=User)
async def register(user_data: UserCreate, current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR]))):
    existing = await db.users.find_one({"email": user_data.email}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    hashed_pw = hash_password(user_data.password)
    user_dict = user_data.model_dump(exclude={'password'})
    new_user = User(**user_dict)
    
    doc = new_user.model_dump()
    doc['hashed_password'] = hashed_pw
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.users.insert_one(doc)
    return new_user

@api_router.post("/auth/login", response_model=TokenResponse)
async def login(login_data: LoginRequest):
    user_doc = await db.users.find_one({"email": login_data.email}, {"_id": 0})
    if not user_doc or not verify_password(login_data.password, user_doc['hashed_password']):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    if not user_doc.get('is_active', True):
        raise HTTPException(status_code=401, detail="Account is inactive")
    
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    user = User(**{k: v for k, v in user_doc.items() if k != 'hashed_password'})
    access_token = create_access_token(data={"sub": user.id, "role": user.role})
    
    return TokenResponse(access_token=access_token, token_type="bearer", user=user)

@api_router.get("/auth/me", response_model=User)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user

# User Management Routes
@api_router.get("/users", response_model=List[User])
async def get_users(current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR, UserRole.MANAGER]))):
    query = {}
    if current_user.role == UserRole.MANAGER:
        query = {"manager_id": current_user.id}
    
    users = await db.users.find(query, {"_id": 0, "hashed_password": 0}).to_list(1000)
    for user in users:
        if isinstance(user['created_at'], str):
            user['created_at'] = datetime.fromisoformat(user['created_at'])
    return users

@api_router.get("/users/{user_id}", response_model=User)
async def get_user(user_id: str, current_user: User = Depends(get_current_user)):
    user_doc = await db.users.find_one({"id": user_id}, {"_id": 0, "hashed_password": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    if isinstance(user_doc['created_at'], str):
        user_doc['created_at'] = datetime.fromisoformat(user_doc['created_at'])
    
    return User(**user_doc)

@api_router.put("/users/{user_id}", response_model=User)
async def update_user(user_id: str, user_update: UserUpdate, current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR]))):
    update_data = {k: v for k, v in user_update.model_dump().items() if v is not None}
    if not update_data:
        raise HTTPException(status_code=400, detail="No data to update")
    
    result = await db.users.update_one({"id": user_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    
    updated_user = await db.users.find_one({"id": user_id}, {"_id": 0, "hashed_password": 0})
    if isinstance(updated_user['created_at'], str):
        updated_user['created_at'] = datetime.fromisoformat(updated_user['created_at'])
    
    return User(**updated_user)

@api_router.delete("/users/{user_id}")
async def delete_user(user_id: str, current_user: User = Depends(require_role([UserRole.ADMIN]))):
    result = await db.users.delete_one({"id": user_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"message": "User deleted successfully"}

# Department Routes
@api_router.post("/departments", response_model=Department)
async def create_department(dept_data: DepartmentCreate, current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR]))):
    dept = Department(**dept_data.model_dump())
    doc = dept.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.departments.insert_one(doc)
    return dept

@api_router.get("/departments", response_model=List[Department])
async def get_departments(current_user: User = Depends(get_current_user)):
    depts = await db.departments.find({}, {"_id": 0}).to_list(1000)
    for dept in depts:
        if isinstance(dept['created_at'], str):
            dept['created_at'] = datetime.fromisoformat(dept['created_at'])
    return depts

@api_router.delete("/departments/{dept_id}")
async def delete_department(dept_id: str, current_user: User = Depends(require_role([UserRole.ADMIN]))):
    result = await db.departments.delete_one({"id": dept_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Department not found")
    return {"message": "Department deleted successfully"}

# Attendance Routes
@api_router.post("/attendance/check-in", response_model=Attendance)
async def check_in(current_user: User = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    existing = await db.attendance.find_one({"user_id": current_user.id, "date": today}, {"_id": 0})
    
    if existing:
        raise HTTPException(status_code=400, detail="Already checked in today")
    
    attendance = Attendance(
        user_id=current_user.id,
        check_in=datetime.now(timezone.utc),
        status=AttendanceStatus.CHECKED_IN,
        date=today
    )
    
    doc = attendance.model_dump()
    doc['check_in'] = doc['check_in'].isoformat()
    await db.attendance.insert_one(doc)
    
    return attendance

@api_router.post("/attendance/check-out", response_model=Attendance)
async def check_out(current_user: User = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    attendance_doc = await db.attendance.find_one(
        {"user_id": current_user.id, "date": today, "status": AttendanceStatus.CHECKED_IN},
        {"_id": 0}
    )
    
    if not attendance_doc:
        raise HTTPException(status_code=400, detail="No active check-in found")
    
    check_out_time = datetime.now(timezone.utc)
    check_in_time = datetime.fromisoformat(attendance_doc['check_in'])
    work_hours = (check_out_time - check_in_time).total_seconds() / 3600
    
    await db.attendance.update_one(
        {"id": attendance_doc['id']},
        {"$set": {
            "check_out": check_out_time.isoformat(),
            "status": AttendanceStatus.CHECKED_OUT,
            "work_hours": round(work_hours, 2)
        }}
    )
    
    updated_doc = await db.attendance.find_one({"id": attendance_doc['id']}, {"_id": 0})
    updated_doc['check_in'] = datetime.fromisoformat(updated_doc['check_in'])
    if updated_doc['check_out']:
        updated_doc['check_out'] = datetime.fromisoformat(updated_doc['check_out'])
    
    return Attendance(**updated_doc)

@api_router.get("/attendance/my-status")
async def get_my_attendance_status(current_user: User = Depends(get_current_user)):
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    attendance_doc = await db.attendance.find_one(
        {"user_id": current_user.id, "date": today},
        {"_id": 0}
    )
    
    if not attendance_doc:
        return {"status": "not_checked_in", "attendance": None}
    
    if isinstance(attendance_doc['check_in'], str):
        attendance_doc['check_in'] = datetime.fromisoformat(attendance_doc['check_in'])
    if attendance_doc.get('check_out') and isinstance(attendance_doc['check_out'], str):
        attendance_doc['check_out'] = datetime.fromisoformat(attendance_doc['check_out'])
    
    return {"status": attendance_doc['status'], "attendance": Attendance(**attendance_doc)}

@api_router.get("/attendance", response_model=List[Attendance])
async def get_attendance_records(
    user_id: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR, UserRole.MANAGER]))
):
    query = {}
    if user_id:
        query['user_id'] = user_id
    if start_date:
        query['date'] = {"$gte": start_date}
    if end_date:
        if 'date' not in query:
            query['date'] = {}
        query['date']['$lte'] = end_date
    
    records = await db.attendance.find(query, {"_id": 0}).to_list(1000)
    for record in records:
        if isinstance(record['check_in'], str):
            record['check_in'] = datetime.fromisoformat(record['check_in'])
        if record.get('check_out') and isinstance(record['check_out'], str):
            record['check_out'] = datetime.fromisoformat(record['check_out'])
    
    return records

# Leave Management Routes
@api_router.post("/leaves", response_model=Leave)
async def create_leave_request(leave_data: LeaveCreate, current_user: User = Depends(get_current_user)):
    leave = Leave(user_id=current_user.id, **leave_data.model_dump())
    doc = leave.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    await db.leaves.insert_one(doc)
    return leave

@api_router.get("/leaves", response_model=List[Leave])
async def get_leaves(current_user: User = Depends(get_current_user)):
    if current_user.role in [UserRole.ADMIN, UserRole.HR, UserRole.MANAGER]:
        query = {}
    else:
        query = {"user_id": current_user.id}
    
    leaves = await db.leaves.find(query, {"_id": 0}).to_list(1000)
    for leave in leaves:
        if isinstance(leave['created_at'], str):
            leave['created_at'] = datetime.fromisoformat(leave['created_at'])
    return leaves

@api_router.put("/leaves/{leave_id}", response_model=Leave)
async def update_leave_status(
    leave_id: str,
    leave_update: LeaveUpdate,
    current_user: User = Depends(require_role([UserRole.ADMIN, UserRole.HR, UserRole.MANAGER]))
):
    update_data = leave_update.model_dump()
    update_data['approved_by'] = current_user.id
    
    result = await db.leaves.update_one({"id": leave_id}, {"$set": update_data})
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Leave request not found")
    
    updated_leave = await db.leaves.find_one({"id": leave_id}, {"_id": 0})
    if isinstance(updated_leave['created_at'], str):
        updated_leave['created_at'] = datetime.fromisoformat(updated_leave['created_at'])
    
    return Leave(**updated_leave)

# Dashboard Stats
@api_router.get("/dashboard/stats")
async def get_dashboard_stats(current_user: User = Depends(get_current_user)):
    if current_user.role == UserRole.ADMIN:
        total_users = await db.users.count_documents({})
        total_departments = await db.departments.count_documents({})
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_attendance = await db.attendance.count_documents({"date": today})
        pending_leaves = await db.leaves.count_documents({"status": LeaveStatus.PENDING})
        
        return {
            "total_employees": total_users,
            "total_departments": total_departments,
            "today_attendance": today_attendance,
            "pending_leaves": pending_leaves
        }
    
    elif current_user.role == UserRole.HR:
        total_users = await db.users.count_documents({})
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_attendance = await db.attendance.count_documents({"date": today})
        pending_leaves = await db.leaves.count_documents({"status": LeaveStatus.PENDING})
        
        return {
            "total_employees": total_users,
            "today_attendance": today_attendance,
            "pending_leaves": pending_leaves
        }
    
    elif current_user.role == UserRole.MANAGER:
        team_count = await db.users.count_documents({"manager_id": current_user.id})
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        team_ids = [u['id'] for u in await db.users.find({"manager_id": current_user.id}, {"id": 1, "_id": 0}).to_list(1000)]
        team_attendance = await db.attendance.count_documents({"user_id": {"$in": team_ids}, "date": today})
        
        return {
            "team_size": team_count,
            "team_attendance_today": team_attendance
        }
    
    else:
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        my_attendance = await db.attendance.find_one({"user_id": current_user.id, "date": today}, {"_id": 0})
        my_leaves = await db.leaves.count_documents({"user_id": current_user.id})
        
        return {
            "checked_in": my_attendance is not None,
            "total_leaves": my_leaves
        }

# Health check
@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}

# Include router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
