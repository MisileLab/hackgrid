"""Seed data loader for HackGrid demo database.

This script loads sample Korean participant, outlet, and device data into Firestore.
Run with: uv run python backend/scripts/seed_data.py
"""

import os
import sys
from datetime import datetime, timezone

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from dotenv import load_dotenv
from google.cloud import firestore

# Load environment variables
load_dotenv()

# Sample data - Korean names and roles
PARTICIPANTS = [
    {
        "name": "김민수",
        "role": "developer",
        "skills": ["Python", "FastAPI", "PostgreSQL"],
        "interests": ["AI", "클라우드"],
        "looking_for": ["프론트엔드 개발자", "디자이너"],
    },
    {
        "name": "이지수",
        "role": "developer",
        "skills": ["React", "TypeScript", "Tailwind"],
        "interests": ["UI/UX", "스타트업"],
        "looking_for": ["백엔드 개발자", "PM"],
    },
    {
        "name": "박준호",
        "role": "designer",
        "skills": ["Figma", "UI Design", "Prototyping"],
        "interests": ["브랜딩", "UX"],
        "looking_for": ["개발자"],
    },
    {
        "name": "최수현",
        "role": "developer",
        "skills": ["Go", "Kubernetes", "Docker"],
        "interests": ["DevOps", "클라우드"],
        "looking_for": ["풀스택 개발자"],
    },
    {
        "name": "정다인",
        "role": "ai",
        "skills": ["Python", "TensorFlow", "LLM"],
        "interests": ["머신러닝", "GenAI"],
        "looking_for": ["데이터 엔지니어"],
    },
    {
        "name": "한승우",
        "role": "hardware",
        "skills": ["Embedded C", "Arduino", "IoT"],
        "interests": ["IoT", "전력 관리"],
        "looking_for": ["펌웨어 엔지니어"],
    },
    {
        "name": "윤영준",
        "role": "pm",
        "skills": ["Product Strategy", "Roadmapping", "Analytics"],
        "interests": ["스타트업", "B2B"],
        "looking_for": ["개발팀"],
    },
    {
        "name": "송호영",
        "role": "developer",
        "skills": ["Java", "Spring Boot", "MySQL"],
        "interests": ["백엔드", "확장성"],
        "looking_for": ["DevOps 엔지니어"],
    },
    {
        "name": "오지현",
        "role": "designer",
        "skills": ["Illustrator", "Motion Design", "3D"],
        "interests": ["애니메이션", "그래픽"],
        "looking_for": ["개발자"],
    },
    {
        "name": "김현지",
        "role": "developer",
        "skills": ["Vue.js", "Node.js", "MongoDB"],
        "interests": ["풀스택", "SaaS"],
        "looking_for": ["UI/UX 디자이너"],
    },
]

# Sample outlets (5 zones, each with 1 outlet)
OUTLETS = [
    {"name": "A구역 1번", "zone": "A", "max_watts": 1500},
    {"name": "B구역 1번", "zone": "B", "max_watts": 1500},
    {"name": "C구역 1번", "zone": "C", "max_watts": 1500},
    {"name": "D구역 1번", "zone": "D", "max_watts": 1500},
    {"name": "E구역 1번", "zone": "E", "max_watts": 1500},
]

# Sample devices (20 devices spread across 5 outlets, 4 per outlet)
# Format: (name, type, watts, outlet_index)
DEVICES = [
    # Zone A (outlet 0)
    ("MacBook Pro", "laptop", 60, 0),
    ("Dell Monitor", "monitor", 40, 0),
    ("USB-C Charger", "charger", 20, 0),
    ("iPhone Charger", "charger", 15, 0),
    # Zone B (outlet 1)
    ("Asus Laptop", "laptop", 70, 1),
    ("LG Monitor", "monitor", 35, 1),
    ("iPad Pro", "laptop", 30, 1),
    ("Phone Charger", "charger", 12, 1),
    # Zone C (outlet 2)
    ("HP Pavilion", "laptop", 65, 2),
    ("ASUS Monitor", "monitor", 45, 2),
    ("Laptop Stand Heater", "other", 50, 2),
    ("AirPods Charger", "charger", 8, 2),
    # Zone D (outlet 3)
    ("ThinkPad X1", "laptop", 55, 3),
    ("BenQ Monitor", "monitor", 40, 3),
    ("Desk Lamp", "other", 15, 3),
    ("Apple Watch Charger", "charger", 5, 3),
    # Zone E (outlet 4)
    ("MSI Gaming Laptop", "laptop", 80, 4),
    ("RGB Monitor", "monitor", 50, 4),
    ("Gaming Peripherals Hub", "other", 25, 4),
    ("Quick Charger", "charger", 25, 4),
]


def seed_data():
    """Load seed data into Firestore."""
    # Initialize Firestore client
    project_id = os.getenv("GCP_PROJECT_ID")
    if not project_id:
        raise ValueError("GCP_PROJECT_ID environment variable not set")

    db = firestore.Client(project=project_id, database="default")
    timestamp = datetime.now(timezone.utc).isoformat() + "Z"

    print("🌱 Starting seed data load...")
    print(f"📦 Project ID: {project_id}")

    try:
        # Load outlets first (needed for device references)
        print(f"\n📍 Loading {len(OUTLETS)} outlets...")
        outlet_ids = {}
        for outlet in OUTLETS:
            outlet_data = {
                **outlet,
                "created_at": timestamp,
            }
            doc = db.collection("outlets").document()
            doc.set(outlet_data)
            outlet_ids[outlet["zone"]] = doc.id
            print(f"   ✓ {outlet['name']} (ID: {doc.id[:8]}...)")

        # Load participants
        print(f"\n👥 Loading {len(PARTICIPANTS)} participants...")
        for participant in PARTICIPANTS:
            participant_data = {
                **participant,
                "created_at": timestamp,
            }
            doc = db.collection("participants").document()
            doc.set(participant_data)
            print(f"   ✓ {participant['name']} ({participant['role']})")

        # Load devices
        print(f"\n⚡ Loading {len(DEVICES)} devices...")
        for device_name, device_type, watts, outlet_idx in DEVICES:
            outlet_zone = OUTLETS[outlet_idx]["zone"]
            outlet_id = outlet_ids[outlet_zone]

            device_data = {
                "name": device_name,
                "type": device_type,
                "watts": watts,
                "outlet_id": outlet_id,
                "created_at": timestamp,
            }
            doc = db.collection("devices").document()
            doc.set(device_data)
            print(f"   ✓ {device_name} ({watts}W → {outlet_zone}구역)")

        print("\n✅ Seed data loaded successfully!")
        print(f"   • Participants: {len(PARTICIPANTS)}")
        print(f"   • Outlets: {len(OUTLETS)}")
        print(f"   • Devices: {len(DEVICES)}")
        print("\n📊 Verify with:")
        print("   curl -s http://127.0.0.1:8000/api/participants/ | jq '.total'")
        print("   curl -s http://127.0.0.1:8000/api/outlets/ | jq '.total'")
        print("   curl -s http://127.0.0.1:8000/api/devices/ | jq '.total'")

    except Exception as e:
        print(f"\n❌ Error loading seed data: {e}")
        raise


if __name__ == "__main__":
    seed_data()
