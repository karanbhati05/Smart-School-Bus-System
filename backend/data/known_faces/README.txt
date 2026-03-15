Store clear front-face photos here for recognition training.

Option A (recommended):
- Create one folder per face_label and place multiple photos inside.
- Example:
	- karan/1.jpg, karan/2.jpg, karan/3.jpg
	- divyesh/1.jpg, divyesh/2.jpg

Option B (flat folder):
- Use files named <face_label>__N.jpg
- Example:
	- karan__1.jpg, karan__2.jpg
	- nikita_mam__1.jpg, nikita_mam__2.jpg

Option C (also supported):
- Use files named <face_label>_N.jpg
- Example:
	- karan_1.jpg, karan_2.jpg
	- nikita_mam_1.jpg, nikita_mam_2.jpg

Single photo is also supported:
- karan.jpg, divyesh.jpg, abhishek.jpg, dev.jpg, nikita_mam.jpg

Important:
- face_label must match backend/seed_data.py student entries.
- Use 3 to 8 photos per person with different angles/lighting for better recognition.
