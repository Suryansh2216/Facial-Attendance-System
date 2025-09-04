Face Recognition Attendance System 🎓
📌 Overview

This project is an AI-powered attendance management system that uses face recognition to automatically mark attendance.
Instead of manual roll calls or RFID cards, the system captures the student’s face, recognizes it using DeepFace AI, and logs the attendance into a MySQL database.

Built with:

Python (Tkinter for GUI)

OpenCV (Face Detection)

DeepFace (Facenet model for embeddings)

MySQL (Attendance & user data management)

🚀 Features

✅ Automatic face detection & recognition
✅ Marks attendance in MySQL database
✅ GUI for ease of use (Tkinter)
✅ Option to view & manage registered users
✅ Secure storage of face embeddings using Pickle
✅ Works offline after initial setup

🛠️ Technologies Used

Python 3.10+

DeepFace (Facenet backend)

OpenCV

Tkinter (Graphical User Interface)

MySQL (Database for students & attendance records)

Pickle (Serialization of face embeddings)

⚙️ How It Works

Register Student – Capture face, enter name & roll number, store face embeddings in DB.

Face Recognition – Webcam captures live face & compares with stored encodings.

Attendance Logging – If recognized, attendance is marked in MySQL database with timestamp.

Admin Panel – View students, attendance records, and export reports.

📂 Database Structure

Table: students

id (INT, PK)

name (VARCHAR)

roll_number (VARCHAR)

face_encoding (BLOB)

registration_date (DATETIME)

Table: attendance

id (INT, PK)

student_id (FK → students.id)

date (DATE)

time (TIME)

▶️ How to Run

Clone this repository:

git clone https://github.com/yourusername/face-attendance-system.git
cd face-attendance-system


Install dependencies:

pip install deepface opencv-python mysql-connector-python pillow


Setup MySQL database (create DB & tables as shown above).

Update db_config in the code with your MySQL credentials.

Run the project:

python main.py

📸 Screenshots

(Add GUI screenshots & database snapshots here — use Markdown image links like below)

![GUI Screenshot](images/gui.png)
![Attendance Marked](images/attendance.png)

🔮 Future Enhancements

Integration with SMS/Email alerts for parents/teachers

Export attendance to Excel/PDF

Mobile app version for teachers

Cloud-based database for multiple classrooms