from pathlib import Path
from typing import Any, Optional
import re

import cv2
import numpy as np

try:
    import face_recognition
except Exception:  # pragma: no cover
    face_recognition = None


class FaceRecognitionService:
    def __init__(self, known_faces_dir: str) -> None:
        self.known_faces_dir = Path(known_faces_dir)
        self.known_encodings: list[np.ndarray] = []
        self.known_labels: list[str] = []
        self.lbph_recognizer = None
        self.lbph_label_to_id: dict[str, int] = {}
        self.lbph_id_to_label: dict[int, str] = {}
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        )
        self._loaded = False

    def _extract_face_gray(self, gray_image: np.ndarray) -> Optional[np.ndarray]:
        faces = self.face_cascade.detectMultiScale(
            gray_image,
            scaleFactor=1.05,
            minNeighbors=4,
            minSize=(50, 50),
        )
        if len(faces) == 0:
            return None

        x, y, w, h = sorted(faces, key=lambda f: f[2] * f[3], reverse=True)[0]
        face = gray_image[y : y + h, x : x + w]
        face = cv2.resize(face, (200, 200))
        return cv2.equalizeHist(face)

    def _label_from_path(self, image_path: Path) -> str:
        # Preferred structure: known_faces/<face_label>/<image>.jpg
        if image_path.parent != self.known_faces_dir:
            return image_path.parent.name

        # Flat folder alternative: <face_label>__1.jpg, <face_label>__2.jpg
        # We split only on "__" to keep labels like "nikita_mam" intact.
        stem = image_path.stem
        if "__" in stem:
            return stem.split("__", 1)[0]

        # Also support flat naming like karan_1.jpg, karan_2.jpg.
        match = re.match(r"^(.*)_\d+$", stem)
        if match:
            return match.group(1)

        return stem

    def load_known_faces(self) -> None:
        self.known_encodings.clear()
        self.known_labels.clear()
        self.lbph_label_to_id.clear()
        self.lbph_id_to_label.clear()

        if not self.known_faces_dir.exists():
            self._loaded = True
            return

        if face_recognition is None:
            # Fallback mode for environments where dlib/face_recognition is hard to build.
            if not hasattr(cv2, "face"):
                raise RuntimeError(
                    "OpenCV face module not found. Install opencv-contrib-python to use fallback mode."
                )

            train_faces: list[np.ndarray] = []
            train_ids: list[int] = []

            for image_path in self.known_faces_dir.rglob("*"):
                if image_path.is_dir():
                    continue
                if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                    continue

                try:
                    image_bgr = cv2.imread(str(image_path))
                    if image_bgr is None:
                        continue
                    gray = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY)
                    face_sample = self._extract_face_gray(gray)
                    if face_sample is None:
                        continue
                except Exception:
                    continue

                label = self._label_from_path(image_path)
                if label not in self.lbph_label_to_id:
                    label_id = len(self.lbph_label_to_id)
                    self.lbph_label_to_id[label] = label_id
                    self.lbph_id_to_label[label_id] = label

                train_faces.append(face_sample)
                train_ids.append(self.lbph_label_to_id[label])

            if train_faces:
                self.lbph_recognizer = cv2.face.LBPHFaceRecognizer_create()
                self.lbph_recognizer.train(train_faces, np.array(train_ids))

            self._loaded = True
            return

        for image_path in self.known_faces_dir.rglob("*"):
            if image_path.is_dir():
                continue

            if image_path.suffix.lower() not in {".jpg", ".jpeg", ".png"}:
                continue

            try:
                image = face_recognition.load_image_file(str(image_path))
                encodings = face_recognition.face_encodings(image)
            except Exception:
                # Skip invalid/unreadable image files.
                continue

            if not encodings:
                continue

            self.known_encodings.append(encodings[0])
            self.known_labels.append(self._label_from_path(image_path))

        self._loaded = True

    def recognize_frame(self, frame_bgr: np.ndarray) -> list[dict[str, Any]]:
        if not self._loaded:
            self.load_known_faces()

        if face_recognition is None:
            if self.lbph_recognizer is None:
                return []

            gray_frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
            faces = self.face_cascade.detectMultiScale(
                gray_frame,
                scaleFactor=1.05,
                minNeighbors=4,
                minSize=(60, 60),
            )
            results: list[dict[str, Any]] = []

            for (x, y, w, h) in faces:
                roi = gray_frame[y : y + h, x : x + w]
                roi = cv2.resize(roi, (200, 200))
                roi = cv2.equalizeHist(roi)
                label = "unknown"
                confidence_score = 0.0

                try:
                    predicted_id, distance = self.lbph_recognizer.predict(roi)
                    # For LBPH, lower distance means better match.
                    if distance < 95:
                        label = self.lbph_id_to_label.get(int(predicted_id), "unknown")
                        confidence_score = max(0.0, min(1.0, 1.0 - (float(distance) / 100.0)))
                except Exception:
                    pass

                results.append(
                    {
                        "label": label,
                        "confidence": round(confidence_score, 4),
                        "location": {
                            "top": int(y),
                            "right": int(x + w),
                            "bottom": int(y + h),
                            "left": int(x),
                        },
                    }
                )

            return results

        rgb_frame = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        face_locations = face_recognition.face_locations(rgb_frame)
        face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)

        results: list[dict[str, Any]] = []
        for encoding, location in zip(face_encodings, face_locations):
            label = "unknown"
            confidence = 0.0

            if self.known_encodings:
                distances = face_recognition.face_distance(self.known_encodings, encoding)
                best_match_index = int(np.argmin(distances))
                best_distance = float(distances[best_match_index])

                if best_distance < 0.50:
                    label = self.known_labels[best_match_index]
                    confidence = max(0.0, min(1.0, 1.0 - best_distance))

            results.append(
                {
                    "label": label,
                    "confidence": round(confidence, 4),
                    "location": {
                        "top": int(location[0]),
                        "right": int(location[1]),
                        "bottom": int(location[2]),
                        "left": int(location[3]),
                    },
                }
            )

        return results
