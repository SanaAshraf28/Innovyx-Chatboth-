import os
from pathlib import Path

import firebase_admin
from firebase_admin import credentials


def init_firebase():
    if firebase_admin._apps:
        return  # already initialized

    sa_path = os.environ.get("FIREBASE_SERVICE_ACCOUNT")
    if not sa_path:
        raise RuntimeError("FIREBASE_SERVICE_ACCOUNT env var not set. Point it to your service account JSON file.")

    # Resolve relative paths from the project root (.env lives there)
    resolved = Path(sa_path)
    if not resolved.is_absolute():
        # Relative to project root (three levels up from this file: backend  → project root)
        resolved = Path(__file__).parent.parent / sa_path

    if not resolved.exists():
        raise FileNotFoundError(
            f"Firebase service account file not found: {resolved}\n"
            "Download it from Firebase Console → Project Settings → Service Accounts."
        )

    cred = credentials.Certificate(str(resolved))
    firebase_admin.initialize_app(cred)
    print(f"[firebase] Initialized with service account: {resolved.name}")
