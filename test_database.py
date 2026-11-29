
from app.database.connection import SessionLocal
from app.models import UploadBatch


db = SessionLocal()

try:
    batch = UploadBatch(
        status="pending",
        total_files=2
    )

    db.add(batch)
    db.commit()
    db.refresh(batch)

    print("Database connection successful!")
    print("Batch ID:", batch.id)
    print("Batch UUID:", batch.batch_uuid)
    print("Batch Status:", batch.status)

finally:
    db.close()
