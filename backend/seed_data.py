from app.database import SessionLocal
from app.models import CCTVConfig, Student


def run_seed() -> None:
    db = SessionLocal()
    try:
        students = [
            Student(
                name="Karan",
                roll_number="BUS001",
                face_label="karan",
                parent_name="Parent of Karan",
                parent_contact="9000000001",
            ),
            Student(
                name="Divyesh",
                roll_number="BUS002",
                face_label="divyesh",
                parent_name="Parent of Divyesh",
                parent_contact="9000000002",
            ),
            Student(
                name="Abhishek",
                roll_number="BUS003",
                face_label="abhishek",
                parent_name="Parent of Abhishek",
                parent_contact="9000000003",
            ),
            Student(
                name="Dev",
                roll_number="BUS004",
                face_label="dev",
                parent_name="Parent of Dev",
                parent_contact="9000000004",
            ),
            Student(
                name="Nikita Mam",
                roll_number="BUS005",
                face_label="nikita_mam",
                parent_name="Admin Contact",
                parent_contact="9000000005",
            ),
        ]

        for student in students:
            exists = db.query(Student).filter(Student.roll_number == student.roll_number).first()
            if not exists:
                db.add(student)

        config = db.query(CCTVConfig).first()
        if not config:
            db.add(CCTVConfig(name="ESP32-CAM", stream_url="http://192.168.1.50:81/stream", is_active=True))

        db.commit()
        print("Seed completed")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
