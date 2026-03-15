import argparse
import time
from pathlib import Path

import cv2
import httpx

from app.services.face_recognition_service import FaceRecognitionService


def run_worker(api_base: str, camera_index: int, known_faces_dir: str, save_dir: str) -> None:
    recognizer = FaceRecognitionService(known_faces_dir=known_faces_dir)
    recognizer.load_known_faces()

    save_path = Path(save_dir)
    save_path.mkdir(parents=True, exist_ok=True)

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        raise RuntimeError("Could not open webcam")

    recently_marked: dict[str, float] = {}

    print("Webcam worker started. Press 'q' to quit.")
    while True:
        ok, frame = cap.read()
        if not ok:
            continue

        detections = recognizer.recognize_frame(frame)
        now = time.time()

        for detected in detections:
            label = detected["label"]
            confidence = detected["confidence"]
            loc = detected["location"]

            color = (0, 190, 0) if label != "unknown" else (0, 0, 255)
            cv2.rectangle(frame, (loc["left"], loc["top"]), (loc["right"], loc["bottom"]), color, 2)
            cv2.putText(
                frame,
                f"{label} ({confidence:.2f})",
                (loc["left"], max(20, loc["top"] - 10)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                color,
                2,
            )

            if label == "unknown":
                continue

            # Avoid duplicate attendance API calls in quick succession.
            if label in recently_marked and (now - recently_marked[label]) < 120:
                continue

            image_name = f"{label}_{int(now)}.jpg"
            image_path = save_path / image_name
            cv2.imwrite(str(image_path), frame)

            payload = {
                "face_label": label,
                "status": "present",
                "recognized_by": "laptop_webcam",
                "confidence": confidence,
                "image_path": str(image_path).replace("\\", "/"),
            }
            try:
                response = httpx.post(f"{api_base}/api/attendance/mark", json=payload, timeout=10)
                if response.status_code < 300:
                    recently_marked[label] = now
                    print(f"Attendance marked for {label}")
                else:
                    print(f"Attendance API returned {response.status_code}: {response.text}")
            except Exception as exc:
                print(f"Failed to call attendance API: {exc}")

        cv2.imshow("Smart School Bus - Face Recognition", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Laptop webcam attendance worker")
    parser.add_argument("--api-base", default="http://127.0.0.1:8000")
    parser.add_argument("--camera-index", type=int, default=0)
    parser.add_argument("--known-faces-dir", default="data/known_faces")
    parser.add_argument("--save-dir", default="data/captures")
    args = parser.parse_args()

    run_worker(
        api_base=args.api_base,
        camera_index=args.camera_index,
        known_faces_dir=args.known_faces_dir,
        save_dir=args.save_dir,
    )
