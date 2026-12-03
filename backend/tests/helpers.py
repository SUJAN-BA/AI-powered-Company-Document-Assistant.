from datetime import datetime, timezone

from bson import ObjectId

from app.core.security import create_access_token


def add_user(database, *, name="Test User", email="test@example.com", active=True):
    user_id = ObjectId()
    database.users.documents.append(
        {
            "_id": user_id,
            "name": name,
            "email": email,
            "password_hash": "unused-in-these-tests",
            "is_active": active,
            "created_at": datetime.now(timezone.utc),
            "updated_at": datetime.now(timezone.utc),
        }
    )
    return {
        "id": str(user_id),
        "name": name,
        "email": email,
        "is_active": active,
    }, {"Authorization": f"Bearer {create_access_token(str(user_id))}"}
