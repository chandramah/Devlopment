import asyncio
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
import os
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def seed_database():
    mongo_url = os.environ['MONGO_URL']
    db_name = os.environ['DB_NAME']
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    # Clear existing data
    await db.users.delete_many({})
    await db.departments.delete_many({})
    await db.attendance.delete_many({})
    await db.leaves.delete_many({})
    
    print("Cleared existing data...")
    
    # Create departments
    departments = [
        {"id": "dept-001", "name": "Engineering", "description": "Software development team", "created_at": "2024-01-01T00:00:00"},
        {"id": "dept-002", "name": "Human Resources", "description": "HR department", "created_at": "2024-01-01T00:00:00"},
        {"id": "dept-003", "name": "Sales", "description": "Sales and marketing", "created_at": "2024-01-01T00:00:00"},
    ]
    
    await db.departments.insert_many(departments)
    print(f"Created {len(departments)} departments")
    
    # Create users
    users = [
        {
            "id": "user-001",
            "email": "admin@company.com",
            "hashed_password": pwd_context.hash("admin123"),
            "full_name": "Admin User",
            "role": "admin",
            "department_id": None,
            "manager_id": None,
            "phone": "+1234567890",
            "position": "System Administrator",
            "created_at": "2024-01-01T00:00:00",
            "is_active": True
        },
        {
            "id": "user-002",
            "email": "hr@company.com",
            "hashed_password": pwd_context.hash("hr123"),
            "full_name": "HR Manager",
            "role": "hr",
            "department_id": "dept-002",
            "manager_id": None,
            "phone": "+1234567891",
            "position": "HR Manager",
            "created_at": "2024-01-01T00:00:00",
            "is_active": True
        },
        {
            "id": "user-003",
            "email": "manager@company.com",
            "hashed_password": pwd_context.hash("manager123"),
            "full_name": "Team Manager",
            "role": "manager",
            "department_id": "dept-001",
            "manager_id": None,
            "phone": "+1234567892",
            "position": "Engineering Manager",
            "created_at": "2024-01-01T00:00:00",
            "is_active": True
        },
        {
            "id": "user-004",
            "email": "employee@company.com",
            "hashed_password": pwd_context.hash("emp123"),
            "full_name": "John Employee",
            "role": "employee",
            "department_id": "dept-001",
            "manager_id": "user-003",
            "phone": "+1234567893",
            "position": "Software Engineer",
            "created_at": "2024-01-01T00:00:00",
            "is_active": True
        },
        {
            "id": "user-005",
            "email": "jane.dev@company.com",
            "hashed_password": pwd_context.hash("jane123"),
            "full_name": "Jane Developer",
            "role": "employee",
            "department_id": "dept-001",
            "manager_id": "user-003",
            "phone": "+1234567894",
            "position": "Senior Developer",
            "created_at": "2024-01-01T00:00:00",
            "is_active": True
        }
    ]
    
    await db.users.insert_many(users)
    print(f"Created {len(users)} users")
    
    print("\n=== DEMO CREDENTIALS ===")
    print("Admin: admin@company.com / admin123")
    print("HR: hr@company.com / hr123")
    print("Manager: manager@company.com / manager123")
    print("Employee: employee@company.com / emp123")
    print("========================\n")
    
    client.close()
    print("Database seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed_database())
