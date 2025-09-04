import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import mysql.connector
from mysql.connector import Error
import csv
import os
import threading
import time
from datetime import datetime, date, timedelta
from PIL import Image, ImageTk
import cv2
import numpy as np

# Try to import DeepFace, fallback to basic face recognition if not available
try:
    from deepface import DeepFace
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    print("DeepFace not available, using basic face detection")

class SmartAttendanceSystem:
    def __init__(self, root):
        self.root = root
        self.root.title("🎓 Smart Facial Recognition Attendance System")
        self.root.geometry("1000x800")
        self.root.configure(bg="#2c3e50")
        
        # Database Configuration - Update these with your MySQL credentials
        self.DB_CONFIG = {
            'host': 'localhost',
            'user': 'root',          # Change this
            'password': 'ansh2006',          # Change this
            'database': 'attendance_system'
        }
        
        # Initialize variables
        self.class_var = tk.StringVar()
        self.batch_var = tk.StringVar()
        self.student_name_var = tk.StringVar()
        self.student_id_var = tk.StringVar()
        
        # Camera variables
        self.camera = None
        self.camera_running = False
        
        # Connect to database and setup
        self.setup_database()
        self.setup_ui()
        
    def setup_database(self):
        """Setup database connection and create tables"""
        try:
            # Connect to MySQL server first
            temp_conn = mysql.connector.connect(
                host=self.DB_CONFIG['host'],
                user=self.DB_CONFIG['user'],
                password=self.DB_CONFIG['password']
            )
            temp_cursor = temp_conn.cursor()
            temp_cursor.execute(f"CREATE DATABASE IF NOT EXISTS {self.DB_CONFIG['database']}")
            temp_conn.commit()
            temp_conn.close()
            
            # Connect to the specific database
            self.connection = mysql.connector.connect(**self.DB_CONFIG)
            
            # Create tables
            cursor = self.connection.cursor()
            
            # Students table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS students (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(100) NOT NULL,
                    student_id VARCHAR(50) UNIQUE NOT NULL,
                    class VARCHAR(50) NOT NULL,
                    batch VARCHAR(50) NOT NULL,
                    face_image_path VARCHAR(255),
                    email VARCHAR(100),
                    phone VARCHAR(15),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Attendance table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS attendance (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    student_id VARCHAR(50),
                    class VARCHAR(50) NOT NULL,
                    batch VARCHAR(50) NOT NULL,
                    attendance_date DATE NOT NULL,
                    attendance_time TIME NOT NULL,
                    status ENUM('Present', 'Late', 'Absent') DEFAULT 'Present',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE KEY unique_attendance (student_id, attendance_date),
                    FOREIGN KEY (student_id) REFERENCES students(student_id) ON DELETE CASCADE
                )
            """)
            
            self.connection.commit()
            print("✅ Database connected and tables created successfully")
            
        except Error as e:
            messagebox.showerror("Database Error", f"Error setting up database: {e}")
            
    def setup_ui(self):
        """Setup the user interface"""
        # Title
        title_frame = tk.Frame(self.root, bg="#2c3e50", height=80)
        title_frame.pack(fill=tk.X, padx=20, pady=15)
        
        title_label = tk.Label(title_frame, text="🎓 Smart Attendance System", 
                              font=("Arial", 28, "bold"), fg="#ecf0f1", bg="#2c3e50")
        title_label.pack()
        
        subtitle_label = tk.Label(title_frame, text="Facial Recognition Based Attendance Management", 
                                 font=("Arial", 12, "italic"), fg="#bdc3c7", bg="#2c3e50")
        subtitle_label.pack()
        
        # Main container
        main_frame = tk.Frame(self.root, bg="#34495e")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Left panel for controls
        left_panel = tk.Frame(main_frame, bg="#34495e", width=400)
        left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        left_panel.pack_propagate(False)
        
        # Right panel for camera/display
        right_panel = tk.Frame(main_frame, bg="#2c3e50")
        right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Setup panels
        self.setup_left_panel(left_panel)
        self.setup_right_panel(right_panel)
        
        # Status bar
        self.status_label = tk.Label(self.root, text="🟢 System Ready - Select class and batch to begin", 
                                   bg="#27ae60", fg="white", font=("Arial", 12, "bold"), pady=10)
        self.status_label.pack(fill=tk.X, padx=20, pady=10)
        
    def setup_left_panel(self, parent):
        """Setup left control panel"""
        # Class and Batch Selection
        cb_frame = tk.LabelFrame(parent, text="📚 Class & Batch Selection", 
                                font=("Arial", 14, "bold"), fg="#ecf0f1", bg="#34495e", pady=10)
        cb_frame.pack(fill=tk.X, pady=10, padx=10)
        
        # Class
        tk.Label(cb_frame, text="Class:", bg="#34495e", fg="#ecf0f1", 
                font=("Arial", 12)).pack(anchor=tk.W, padx=10, pady=5)
        self.class_combo = ttk.Combobox(cb_frame, textvariable=self.class_var, 
                                       values=["10th", "11th", "12th", "BE-CSE", "BE-ECE", "BE-MECH", "MCA", "MBA"],
                                       font=("Arial", 11), state="readonly")
        self.class_combo.pack(fill=tk.X, padx=10, pady=5)
        
        # Batch
        tk.Label(cb_frame, text="Batch:", bg="#34495e", fg="#ecf0f1",
                font=("Arial", 12)).pack(anchor=tk.W, padx=10, pady=5)
        self.batch_combo = ttk.Combobox(cb_frame, textvariable=self.batch_var, 
                                       values=["A", "B", "C", "D", "Morning", "Evening"],
                                       font=("Arial", 11), state="readonly")
        self.batch_combo.pack(fill=tk.X, padx=10, pady=5)
        
        # Student Registration
        reg_frame = tk.LabelFrame(parent, text="👤 Student Registration", 
                                 font=("Arial", 14, "bold"), fg="#ecf0f1", bg="#34495e", pady=10)
        reg_frame.pack(fill=tk.X, pady=10, padx=10)
        
        # Student Name
        tk.Label(reg_frame, text="Student Name:", bg="#34495e", fg="#ecf0f1",
                font=("Arial", 12)).pack(anchor=tk.W, padx=10, pady=5)
        tk.Entry(reg_frame, textvariable=self.student_name_var, 
                font=("Arial", 11)).pack(fill=tk.X, padx=10, pady=5)
        
        # Student ID
        tk.Label(reg_frame, text="Student ID:", bg="#34495e", fg="#ecf0f1",
                font=("Arial", 12)).pack(anchor=tk.W, padx=10, pady=5)
        tk.Entry(reg_frame, textvariable=self.student_id_var, 
                font=("Arial", 11)).pack(fill=tk.X, padx=10, pady=5)
        
        # Register Button
        tk.Button(reg_frame, text="📷 Register Student", command=self.register_student,
                 bg="#3498db", fg="white", font=("Arial", 12, "bold"), 
                 relief="flat", pady=10).pack(fill=tk.X, padx=10, pady=10)
        
        # Attendance Operations
        att_frame = tk.LabelFrame(parent, text="✅ Attendance Operations", 
                                 font=("Arial", 14, "bold"), fg="#ecf0f1", bg="#34495e", pady=10)
        att_frame.pack(fill=tk.X, pady=10, padx=10)
        
        # Attendance Button
        tk.Button(att_frame, text="🎯 Mark Attendance", command=self.mark_attendance,
                 bg="#27ae60", fg="white", font=("Arial", 14, "bold"), 
                 relief="flat", pady=15).pack(fill=tk.X, padx=10, pady=10)
        
        # Records Management
        records_frame = tk.LabelFrame(parent, text="📊 Records Management", 
                                     font=("Arial", 14, "bold"), fg="#ecf0f1", bg="#34495e", pady=10)
        records_frame.pack(fill=tk.X, pady=10, padx=10)
        
        # Records buttons in grid
        records_btn_frame = tk.Frame(records_frame, bg="#34495e")
        records_btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # View All Records
        tk.Button(records_btn_frame, text="📋 View All Records", command=self.view_all_records,
                 bg="#f39c12", fg="white", font=("Arial", 11, "bold"), 
                 relief="flat", pady=8).grid(row=0, column=0, padx=2, pady=2, sticky="ew")
        
        # View Student Records
        tk.Button(records_btn_frame, text="👥 Student Records", command=self.view_student_records,
                 bg="#e67e22", fg="white", font=("Arial", 11, "bold"), 
                 relief="flat", pady=8).grid(row=0, column=1, padx=2, pady=2, sticky="ew")
        
        # View Daily Records
        tk.Button(records_btn_frame, text="📅 Daily Records", command=self.view_daily_records,
                 bg="#8e44ad", fg="white", font=("Arial", 11, "bold"), 
                 relief="flat", pady=8).grid(row=1, column=0, padx=2, pady=2, sticky="ew")
        
        # Advanced Search
        tk.Button(records_btn_frame, text="🔍 Advanced Search", command=self.advanced_search,
                 bg="#2980b9", fg="white", font=("Arial", 11, "bold"), 
                 relief="flat", pady=8).grid(row=1, column=1, padx=2, pady=2, sticky="ew")
        
        records_btn_frame.columnconfigure(0, weight=1)
        records_btn_frame.columnconfigure(1, weight=1)
        
        # Quick Actions
        actions_frame = tk.LabelFrame(parent, text="⚡ Quick Actions", 
                                     font=("Arial", 14, "bold"), fg="#ecf0f1", bg="#34495e", pady=10)
        actions_frame.pack(fill=tk.X, pady=10, padx=10)
        
        # Buttons grid
        btn_frame = tk.Frame(actions_frame, bg="#34495e")
        btn_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Button(btn_frame, text="💾 Export CSV", command=self.export_csv,
                 bg="#9b59b6", fg="white", font=("Arial", 10, "bold"), 
                 relief="flat", pady=8).grid(row=0, column=0, padx=2, pady=2, sticky="ew")
        
        tk.Button(btn_frame, text="🔄 Clear Fields", command=self.clear_fields,
                 bg="#95a5a6", fg="white", font=("Arial", 10, "bold"), 
                 relief="flat", pady=8).grid(row=0, column=1, padx=2, pady=2, sticky="ew")
        
        tk.Button(btn_frame, text="📈 Statistics", command=self.show_statistics,
                 bg="#1abc9c", fg="white", font=("Arial", 10, "bold"), 
                 relief="flat", pady=8).grid(row=1, column=0, padx=2, pady=2, sticky="ew")
        
        tk.Button(btn_frame, text="🗑️ Delete Records", command=self.delete_records,
                 bg="#e74c3c", fg="white", font=("Arial", 10, "bold"), 
                 relief="flat", pady=8).grid(row=1, column=1, padx=2, pady=2, sticky="ew")
        
        btn_frame.columnconfigure(0, weight=1)
        btn_frame.columnconfigure(1, weight=1)
        
    def setup_right_panel(self, parent):
        """Setup right panel for camera display"""
        # Camera display area
        camera_frame = tk.Frame(parent, bg="#2c3e50")
        camera_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        tk.Label(camera_frame, text="📹 Camera View", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 16, "bold")).pack(pady=10)
        
        # Camera display label
        self.camera_label = tk.Label(camera_frame, text="Camera will appear here\n\nReady for operation", 
                                   bg="#34495e", fg="#ecf0f1", font=("Arial", 14),
                                   width=60, height=20, relief="solid", bd=2)
        self.camera_label.pack(pady=10, expand=True)
        
        # Instructions
        instructions_frame = tk.Frame(camera_frame, bg="#2c3e50")
        instructions_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(instructions_frame, text="📋 Instructions:", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 12, "bold")).pack(anchor=tk.W)
        tk.Label(instructions_frame, text="1. Select Class and Batch", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        tk.Label(instructions_frame, text="2. For new students: Enter name and ID, then click Register", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        tk.Label(instructions_frame, text="3. For attendance: Click Mark Attendance", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 10)).pack(anchor=tk.W, padx=20)
        tk.Label(instructions_frame, text="4. Camera controls: 'c' to capture, 'q' to quit", 
                bg="#2c3e50", fg="#ecf0f1", font=("Arial", 10)).pack(anchor=tk.W, padx=20)

    # ===== RECORDS VIEWING METHODS =====
    
    def view_all_records(self):
        """View all attendance records with filtering options"""
        records_window = tk.Toplevel(self.root)
        records_window.title("📊 All Attendance Records")
        records_window.geometry("1200x700")
        records_window.configure(bg="#2c3e50")
        
        # Title
        title_frame = tk.Frame(records_window, bg="#2c3e50")
        title_frame.pack(fill=tk.X, pady=10)
        
        tk.Label(title_frame, text="📊 All Attendance Records", 
                font=("Arial", 20, "bold"), bg="#2c3e50", fg="#ecf0f1").pack()
        
        # Filter frame
        filter_frame = tk.LabelFrame(records_window, text="🔍 Filters", 
                                    font=("Arial", 12, "bold"), fg="#ecf0f1", bg="#34495e")
        filter_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Filter controls
        filter_controls = tk.Frame(filter_frame, bg="#34495e")
        filter_controls.pack(fill=tk.X, padx=10, pady=10)
        
        # Class filter
        tk.Label(filter_controls, text="Class:", bg="#34495e", fg="#ecf0f1").grid(row=0, column=0, padx=5, pady=5)
        class_filter_var = tk.StringVar()
        class_filter = ttk.Combobox(filter_controls, textvariable=class_filter_var, 
                                   values=["All"] + ["10th", "11th", "12th", "BE-CSE", "BE-ECE", "BE-MECH", "MCA", "MBA"],
                                   state="readonly", width=10)
        class_filter.set("All")
        class_filter.grid(row=0, column=1, padx=5, pady=5)
        
        # Batch filter
        tk.Label(filter_controls, text="Batch:", bg="#34495e", fg="#ecf0f1").grid(row=0, column=2, padx=5, pady=5)
        batch_filter_var = tk.StringVar()
        batch_filter = ttk.Combobox(filter_controls, textvariable=batch_filter_var, 
                                   values=["All"] + ["A", "B", "C", "D", "Morning", "Evening"],
                                   state="readonly", width=10)
        batch_filter.set("All")
        batch_filter.grid(row=0, column=3, padx=5, pady=5)
        
        # Date filter
        tk.Label(filter_controls, text="Date Range:", bg="#34495e", fg="#ecf0f1").grid(row=0, column=4, padx=5, pady=5)
        date_filter_var = tk.StringVar()
        date_filter = ttk.Combobox(filter_controls, textvariable=date_filter_var, 
                                  values=["All", "Today", "Yesterday", "This Week", "This Month"],
                                  state="readonly", width=12)
        date_filter.set("All")
        date_filter.grid(row=0, column=5, padx=5, pady=5)
        
        # Apply filter button
        def apply_filters():
            self.load_filtered_records(tree, class_filter_var.get(), batch_filter_var.get(), date_filter_var.get())
            
        tk.Button(filter_controls, text="Apply Filters", command=apply_filters,
                 bg="#3498db", fg="white", font=("Arial", 10, "bold")).grid(row=0, column=6, padx=10, pady=5)
        
        # Records display
        records_display_frame = tk.Frame(records_window, bg="#2c3e50")
        records_display_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Treeview for records
        columns = ("Student Name", "Student ID", "Class", "Batch", "Date", "Time", "Status")
        tree = ttk.Treeview(records_display_frame, columns=columns, show="headings", height=20)
        
        # Configure columns
        tree.heading("Student Name", text="Student Name")
        tree.heading("Student ID", text="Student ID")
        tree.heading("Class", text="Class")
        tree.heading("Batch", text="Batch")
        tree.heading("Date", text="Date")
        tree.heading("Time", text="Time")
        tree.heading("Status", text="Status")
        
        tree.column("Student Name", width=150)
        tree.column("Student ID", width=100)
        tree.column("Class", width=80)
        tree.column("Batch", width=80)
        tree.column("Date", width=100)
        tree.column("Time", width=100)
        tree.column("Status", width=80)
        
        # Scrollbars
        v_scrollbar = ttk.Scrollbar(records_display_frame, orient=tk.VERTICAL, command=tree.yview)
        h_scrollbar = ttk.Scrollbar(records_display_frame, orient=tk.HORIZONTAL, command=tree.xview)
        tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # Pack treeview and scrollbars
        tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")
        
        records_display_frame.grid_rowconfigure(0, weight=1)
        records_display_frame.grid_columnconfigure(0, weight=1)
        
        # Load initial data
        self.load_filtered_records(tree, "All", "All", "All")
        
        # Summary frame
        summary_frame = tk.Frame(records_window, bg="#34495e")
        summary_frame.pack(fill=tk.X, padx=20, pady=10)
        
        self.summary_label = tk.Label(summary_frame, text="", 
                                     bg="#34495e", fg="#ecf0f1", font=("Arial", 12, "bold"))
        self.summary_label.pack(side=tk.LEFT, padx=20)
        
        # Export button
        tk.Button(summary_frame, text="💾 Export Filtered Data", 
                 command=lambda: self.export_filtered_data(tree),
                 bg="#27ae60", fg="white", font=("Arial", 11, "bold")).pack(side=tk.RIGHT, padx=20)
    
    def load_filtered_records(self, tree, class_filter, batch_filter, date_filter):
        """Load records based on filters"""
        # Clear existing items
        for item in tree.get_children():
            tree.delete(item)
            
        try:
            cursor = self.connection.cursor()
            
            # Build query based on filters
            query = """
            SELECT s.name, s.student_id, s.class, s.batch, a.attendance_date, a.attendance_time, a.status
            FROM attendance a
            JOIN students s ON a.student_id = s.student_id
            WHERE 1=1
            """
            params = []
            
            # Apply class filter
            if class_filter != "All":
                query += " AND s.class = %s"
                params.append(class_filter)
                
            # Apply batch filter
            if batch_filter != "All":
                query += " AND s.batch = %s"
                params.append(batch_filter)
                
            # Apply date filter
            if date_filter == "Today":
                query += " AND a.attendance_date = CURDATE()"
            elif date_filter == "Yesterday":
                query += " AND a.attendance_date = DATE_SUB(CURDATE(), INTERVAL 1 DAY)"
            elif date_filter == "This Week":
                query += " AND a.attendance_date >= DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY)"
            elif date_filter == "This Month":
                query += " AND YEAR(a.attendance_date) = YEAR(CURDATE()) AND MONTH(a.attendance_date) = MONTH(CURDATE())"
                
            query += " ORDER BY a.attendance_date DESC, a.attendance_time DESC"
            
            cursor.execute(query, params)
            records = cursor.fetchall()
            
            # Insert records into treeview
            for record in records:
                tree.insert("", tk.END, values=record)
                
            # Update summary
            if hasattr(self, 'summary_label'):
                self.summary_label.config(text=f"Total Records: {len(records)}")
                
        except Error as e:
            messagebox.showerror("Error", f"Failed to load records: {e}")
            
    def view_student_records(self):
        """View all registered students"""
        students_window = tk.Toplevel(self.root)
        students_window.title("👥 Student Records")
        students_window.geometry("1000x600")
        students_window.configure(bg="#2c3e50")
        
        # Title
        tk.Label(students_window, text="👥 Registered Students", 
                font=("Arial", 20, "bold"), bg="#2c3e50", fg="#ecf0f1").pack(pady=20)
        
        # Students display
        students_frame = tk.Frame(students_window, bg="#2c3e50")
        students_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Treeview for students
        columns = ("Name", "Student ID", "Class", "Batch", "Registration Date", "Total Attendance")
        students_tree = ttk.Treeview(students_frame, columns=columns, show="headings", height=20)
        
        # Configure columns
        for col in columns:
            students_tree.heading(col, text=col)
            
        students_tree.column("Name", width=150)
        students_tree.column("Student ID", width=100)
        students_tree.column("Class", width=80)
        students_tree.column("Batch", width=80)
        students_tree.column("Registration Date", width=120)
        students_tree.column("Total Attendance", width=120)
        
        # Load student data
        self.load_student_data(students_tree)
        
        # Scrollbar
        students_scrollbar = ttk.Scrollbar(students_frame, orient=tk.VERTICAL, command=students_tree.yview)
        students_tree.configure(yscrollcommand=students_scrollbar.set)
        
        students_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        students_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Buttons frame
        buttons_frame = tk.Frame(students_window, bg="#34495e")
        buttons_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Button(buttons_frame, text="🔄 Refresh", 
                 command=lambda: self.load_student_data(students_tree),
                 bg="#3498db", fg="white", font=("Arial", 11, "bold")).pack(side=tk.LEFT, padx=10)
        
        tk.Button(buttons_frame, text="💾 Export Students", 
                 command=lambda: self.export_student_data(students_tree),
                 bg="#27ae60", fg="white", font=("Arial", 11, "bold")).pack(side=tk.RIGHT, padx=10)
        
    def load_student_data(self, tree):
        """Load student data into treeview"""
        # Clear existing items
        for item in tree.get_children():
            tree.delete(item)
            
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT s.name, s.student_id, s.class, s.batch, DATE(s.created_at),
                   COUNT(a.id) as attendance_count
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.id, s.name, s.student_id, s.class, s.batch, s.created_at
            ORDER BY s.created_at DESC
            """
            cursor.execute(query)
            students = cursor.fetchall()
            
            for student in students:
                tree.insert("", tk.END, values=student)
                
        except Error as e:
            messagebox.showerror("Error", f"Failed to load student data: {e}")
            
    def view_daily_records(self):
        """View daily attendance summary"""
        daily_window = tk.Toplevel(self.root)
        daily_window.title("📅 Daily Attendance Records")
        daily_window.geometry("900x600")
        daily_window.configure(bg="#2c3e50")
        
        # Title
        tk.Label(daily_window, text="📅 Daily Attendance Summary", 
                font=("Arial", 18, "bold"), bg="#2c3e50", fg="#ecf0f1").pack(pady=20)
        
        # Date selection frame
        date_frame = tk.Frame(daily_window, bg="#34495e")
        date_frame.pack(fill=tk.X, padx=20, pady=10)
        
        tk.Label(date_frame, text="Select Date:", bg="#34495e", fg="#ecf0f1", 
                font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=10)
        
        # Date selection (simplified - you can enhance with date picker)
        date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        date_options = []
        for i in range(30):  # Last 30 days
            date_options.append((datetime.now() - timedelta(days=i)).strftime('%Y-%m-%d'))
            
        date_combo = ttk.Combobox(date_frame, textvariable=date_var, values=date_options, width=15)
        date_combo.pack(side=tk.LEFT, padx=10)
        
        def load_daily_data():
            self.load_daily_attendance_data(daily_tree, date_var.get())
            
        tk.Button(date_frame, text="Load Data", command=load_daily_data,
                 bg="#3498db", fg="white", font=("Arial", 10, "bold")).pack(side=tk.LEFT, padx=10)
        
        # Daily records display
        daily_frame = tk.Frame(daily_window, bg="#2c3e50")
        daily_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Treeview for daily records
        columns = ("Class", "Batch", "Total Students", "Present", "Absent", "Attendance %")
        daily_tree = ttk.Treeview(daily_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            daily_tree.heading(col, text=col)
            daily_tree.column(col, width=120)
        
        # Load initial data
        self.load_daily_attendance_data(daily_tree, date_var.get())
        
        # Scrollbar
        daily_scrollbar = ttk.Scrollbar(daily_frame, orient=tk.VERTICAL, command=daily_tree.yview)
        daily_tree.configure(yscrollcommand=daily_scrollbar.set)
        
        daily_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        daily_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def load_daily_attendance_data(self, tree, selected_date):
        """Load daily attendance summary data"""
        # Clear existing items
        for item in tree.get_children():
            tree.delete(item)
            
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT s.class, s.batch, 
                   COUNT(DISTINCT s.student_id) as total_students,
                   COUNT(DISTINCT a.student_id) as present_students,
                   (COUNT(DISTINCT s.student_id) - COUNT(DISTINCT a.student_id)) as absent_students,
                   ROUND((COUNT(DISTINCT a.student_id) / COUNT(DISTINCT s.student_id)) * 100, 2) as attendance_percentage
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id AND a.attendance_date = %s
            GROUP BY s.class, s.batch
            ORDER BY s.class, s.batch
            """
            cursor.execute(query, (selected_date,))
            daily_data = cursor.fetchall()
            
            for record in daily_data:
                class_name, batch, total, present, absent, percentage = record
                tree.insert("", tk.END, values=(class_name, batch, total, present, absent, f"{percentage}%"))
                
        except Error as e:
            messagebox.showerror("Error", f"Failed to load daily data: {e}")
            
    def advanced_search(self):
        """Advanced search functionality"""
        search_window = tk.Toplevel(self.root)
        search_window.title("🔍 Advanced Search")
        search_window.geometry("800x600")
        search_window.configure(bg="#2c3e50")
        
        # Title
        tk.Label(search_window, text="🔍 Advanced Search", 
                font=("Arial", 18, "bold"), bg="#2c3e50", fg="#ecf0f1").pack(pady=20)
        
        # Search criteria frame
        criteria_frame = tk.LabelFrame(search_window, text="Search Criteria", 
                                      font=("Arial", 12, "bold"), fg="#ecf0f1", bg="#34495e")
        criteria_frame.pack(fill=tk.X, padx=20, pady=10)
        
        # Search fields
        fields_frame = tk.Frame(criteria_frame, bg="#34495e")
        fields_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Student name search
        tk.Label(fields_frame, text="Student Name:", bg="#34495e", fg="#ecf0f1").grid(row=0, column=0, sticky="w", padx=5, pady=5)
        name_search_var = tk.StringVar()
        tk.Entry(fields_frame, textvariable=name_search_var, width=20).grid(row=0, column=1, padx=5, pady=5)
        
        # Student ID search
        tk.Label(fields_frame, text="Student ID:", bg="#34495e", fg="#ecf0f1").grid(row=0, column=2, sticky="w", padx=5, pady=5)
        id_search_var = tk.StringVar()
        tk.Entry(fields_frame, textvariable=id_search_var, width=20).grid(row=0, column=3, padx=5, pady=5)
        
        # Date range
        tk.Label(fields_frame, text="From Date:", bg="#34495e", fg="#ecf0f1").grid(row=1, column=0, sticky="w", padx=5, pady=5)
        from_date_var = tk.StringVar()
        tk.Entry(fields_frame, textvariable=from_date_var, width=20).grid(row=1, column=1, padx=5, pady=5)
        
        tk.Label(fields_frame, text="To Date:", bg="#34495e", fg="#ecf0f1").grid(row=1, column=2, sticky="w", padx=5, pady=5)
        to_date_var = tk.StringVar()
        tk.Entry(fields_frame, textvariable=to_date_var, width=20).grid(row=1, column=3, padx=5, pady=5)
        
        # Search button
        def perform_search():
            self.perform_advanced_search(search_tree, name_search_var.get(), id_search_var.get(),
                                        from_date_var.get(), to_date_var.get())
            
        tk.Button(criteria_frame, text="🔍 Search", command=perform_search,
                 bg="#e74c3c", fg="white", font=("Arial", 12, "bold")).pack(pady=10)
        
        # Results display
        results_frame = tk.Frame(search_window, bg="#2c3e50")
        results_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        
        # Treeview for search results
        columns = ("Student Name", "Student ID", "Class", "Batch", "Date", "Time")
        search_tree = ttk.Treeview(results_frame, columns=columns, show="headings", height=15)
        
        for col in columns:
            search_tree.heading(col, text=col)
            
        search_tree.column("Student Name", width=120)
        search_tree.column("Student ID", width=100)
        search_tree.column("Class", width=80)
        search_tree.column("Batch", width=80)
        search_tree.column("Date", width=100)
        search_tree.column("Time", width=100)
        
        # Scrollbar
        search_scrollbar = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=search_tree.yview)
        search_tree.configure(yscrollcommand=search_scrollbar.set)
        
        search_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        search_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
    def perform_advanced_search(self, tree, name_search, id_search, from_date, to_date):
        """Perform advanced search based on criteria"""
        # Clear existing items
        for item in tree.get_children():
            tree.delete(item)
            
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT s.name, s.student_id, s.class, s.batch, a.attendance_date, a.attendance_time
            FROM attendance a
            JOIN students s ON a.student_id = s.student_id
            WHERE 1=1
            """
            params = []
            
            # Add search conditions
            if name_search:
                query += " AND s.name LIKE %s"
                params.append(f"%{name_search}%")
                
            if id_search:
                query += " AND s.student_id LIKE %s"
                params.append(f"%{id_search}%")
                
            if from_date:
                query += " AND a.attendance_date >= %s"
                params.append(from_date)
                
            if to_date:
                query += " AND a.attendance_date <= %s"
                params.append(to_date)
                
            query += " ORDER BY a.attendance_date DESC, a.attendance_time DESC"
            
            cursor.execute(query, params)
            results = cursor.fetchall()
            
            for result in results:
                tree.insert("", tk.END, values=result)
                
        except Error as e:
            messagebox.showerror("Error", f"Search failed: {e}")
            
    def delete_records(self):
        """Delete records with confirmation"""
        if not self.class_var.get() or not self.batch_var.get():
            messagebox.showerror("Error", "Please select class and batch first!")
            return
            
        class_name = self.class_var.get()
        batch_name = self.batch_var.get()
        
        # Confirmation dialog
        response = messagebox.askyesno(
            "Confirm Deletion",
            f"Are you sure you want to delete ALL attendance records for {class_name} Batch {batch_name}?\n\nThis action cannot be undone!",
            icon="warning"
        )
        
        if response:
            try:
                cursor = self.connection.cursor()
                cursor.execute("DELETE FROM attendance WHERE class = %s AND batch = %s", (class_name, batch_name))
                deleted_count = cursor.rowcount
                self.connection.commit()
                
                messagebox.showinfo("Success", f"Deleted {deleted_count} attendance records for {class_name} Batch {batch_name}")
                self.update_status(f"✅ Deleted {deleted_count} records", "#e74c3c")
                
            except Error as e:
                messagebox.showerror("Error", f"Failed to delete records: {e}")
                
    def export_filtered_data(self, tree):
        """Export filtered data from treeview"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Export filtered records"
        )
        
        if filename:
            try:
                with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    
                    # Write headers
                    headers = [tree.heading(col)['text'] for col in tree['columns']]
                    writer.writerow(headers)
                    
                    # Write data
                    for item in tree.get_children():
                        writer.writerow(tree.item(item)['values'])
                        
                messagebox.showinfo("Success", f"Data exported to {filename}")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export data: {e}")
                
    def export_student_data(self, tree):
        """Export student data"""
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Export student records",
            initialname=f"students_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        
        if filename:
            self.export_filtered_data(tree)

    # ===== EXISTING METHODS (register_student, mark_attendance, etc.) =====
    
    def register_student(self):
        """Register a new student with face capture"""
        # Validate inputs
        if not self.validate_inputs():
            return
            
        class_name = self.class_var.get()
        batch_name = self.batch_var.get()
        student_name = self.student_name_var.get().strip()
        student_id = self.student_id_var.get().strip()
        
        # Check if student already exists
        if self.student_exists(student_id):
            messagebox.showwarning("Warning", "Student ID already registered!")
            return
            
        self.update_status("📷 Opening camera for registration...", "#f39c12")
        
        # Start camera registration in thread
        threading.Thread(target=self.capture_and_register, 
                        args=(student_name, student_id, class_name, batch_name), 
                        daemon=True).start()
        
    def capture_and_register(self, student_name, student_id, class_name, batch_name):
        """Capture face and register student"""
        try:
            # Initialize camera
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Error", "Could not open camera!")
                return
                
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Face cascade for detection
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            registered = False
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Detect faces
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                
                # Draw rectangles around faces
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(frame, "Face detected - Press 'c' to capture", (x, y-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)
                
                # Add text overlay
                cv2.putText(frame, f"Registering: {student_name} ({student_id})", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, "Press 'c' to capture, 'q' to quit", (10, frame.shape[0] - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                cv2.imshow("Student Registration", frame)
                
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('c') and len(faces) > 0:
                    # Save face image
                    face_dir = "student_faces"
                    os.makedirs(face_dir, exist_ok=True)
                    
                    face_filename = f"{student_id}_{student_name.replace(' ', '_')}_{class_name}_{batch_name}.jpg"
                    face_path = os.path.join(face_dir, face_filename)
                    cv2.imwrite(face_path, frame)
                    
                    # Save to database
                    if self.save_student_to_db(student_name, student_id, class_name, batch_name, face_path):
                        self.update_status(f"✅ Registration successful for {student_name}!", "#27ae60")
                        messagebox.showinfo("Success", f"Student {student_name} registered successfully!")
                        registered = True
                    else:
                        self.update_status("❌ Registration failed!", "#e74c3c")
                        messagebox.showerror("Error", "Failed to save student to database!")
                    break
                    
                elif key == ord('q'):
                    break
                    
            cap.release()
            cv2.destroyAllWindows()
            
            if registered:
                # Clear form
                self.student_name_var.set("")
                self.student_id_var.set("")
                
        except Exception as e:
            messagebox.showerror("Error", f"Registration failed: {str(e)}")
            self.update_status("❌ Registration error!", "#e74c3c")
            
    def mark_attendance(self):
        """Mark attendance using facial recognition"""
        if not self.class_var.get() or not self.batch_var.get():
            messagebox.showerror("Error", "Please select class and batch!")
            return
            
        class_name = self.class_var.get()
        batch_name = self.batch_var.get()
        
        # Get registered students
        students = self.get_students_by_class_batch(class_name, batch_name)
        if not students:
            messagebox.showwarning("Warning", "No registered students found for this class and batch!")
            return
            
        self.update_status("🎯 Opening camera for attendance...", "#3498db")
        
        # Start attendance marking in thread
        threading.Thread(target=self.capture_and_mark_attendance, 
                        args=(class_name, batch_name, students), 
                        daemon=True).start()
        
    def capture_and_mark_attendance(self, class_name, batch_name, students):
        """Capture face and mark attendance"""
        try:
            # Initialize camera
            cap = cv2.VideoCapture(0)
            if not cap.isOpened():
                messagebox.showerror("Error", "Could not open camera!")
                return
                
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            
            # Face cascade for detection
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Detect faces
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = face_cascade.detectMultiScale(gray, 1.1, 4)
                
                # Draw rectangles around faces
                for (x, y, w, h) in faces:
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)
                    cv2.putText(frame, "Analyzing face...", (x, y-10), 
                               cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
                
                # Add text overlay
                cv2.putText(frame, f"Attendance: {class_name} Batch {batch_name}", (10, 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
                cv2.putText(frame, f"Students: {len(students)} | Press 'r' to recognize, 'q' to quit", 
                           (10, frame.shape[0] - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
                
                cv2.imshow("Mark Attendance", frame)
                
                key = cv2.waitKey(1) & 0xFF
                
                if key == ord('r') and len(faces) > 0:
                    # Try to recognize face
                    recognized_student = self.recognize_face(frame, students)
                    
                    if recognized_student:
                        student_id, student_name = recognized_student
                        
                        # Check if attendance already marked
                        if self.attendance_marked_today(student_id):
                            message = f"Attendance already marked for {student_name} today!"
                            self.update_status(f"⚠️ {message}", "#f39c12")
                            messagebox.showinfo("Info", message)
                        else:
                            # Mark attendance
                            if self.save_attendance_to_db(student_id, class_name, batch_name):
                                message = f"Attendance marked for {student_name}!"
                                self.update_status(f"✅ {message}", "#27ae60")
                                messagebox.showinfo("Success", message)
                            else:
                                message = "Failed to mark attendance!"
                                self.update_status(f"❌ {message}", "#e74c3c")
                                messagebox.showerror("Error", message)
                        
                        time.sleep(2)  # Pause before continuing
                        
                elif key == ord('q'):
                    break
                    
            cap.release()
            cv2.destroyAllWindows()
            
        except Exception as e:
            messagebox.showerror("Error", f"Attendance marking failed: {str(e)}")
            self.update_status("❌ Attendance error!", "#e74c3c")
            
    def recognize_face(self, frame, students):
        """Recognize face in frame against registered students"""
        try:
            # Save current frame temporarily
            temp_path = "temp_recognition.jpg"
            cv2.imwrite(temp_path, frame)
            
            best_match = None
            
            if DEEPFACE_AVAILABLE:
                # Use DeepFace for recognition
                min_distance = float('inf')
                
                for student_id, student_name, face_path in students:
                    if os.path.exists(face_path):
                        try:
                            result = DeepFace.verify(
                                img1_path=temp_path,
                                img2_path=face_path,
                                enforce_detection=False,
                                model_name='VGG-Face'
                            )
                            
                            if result['verified'] and result['distance'] < min_distance:
                                min_distance = result['distance']
                                best_match = (student_id, student_name)
                                
                        except Exception as e:
                            print(f"Error comparing with {student_name}: {e}")
                            
            else:
                # Basic face comparison using template matching
                gray_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                
                best_score = 0
                for student_id, student_name, face_path in students:
                    if os.path.exists(face_path):
                        try:
                            template = cv2.imread(face_path, 0)
                            if template is not None:
                                result = cv2.matchTemplate(gray_frame, template, cv2.TM_CCOEFF_NORMED)
                                _, max_val, _, _ = cv2.minMaxLoc(result)
                                
                                if max_val > best_score and max_val > 0.3:  # Threshold
                                    best_score = max_val
                                    best_match = (student_id, student_name)
                                    
                        except Exception as e:
                            print(f"Error comparing with {student_name}: {e}")
            
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)
                
            return best_match
            
        except Exception as e:
            print(f"Recognition error: {e}")
            return None
            
    def export_csv(self):
        """Export attendance records to CSV"""
        if not self.class_var.get() or not self.batch_var.get():
            messagebox.showerror("Error", "Please select class and batch!")
            return
            
        class_name = self.class_var.get()
        batch_name = self.batch_var.get()
        
        # Get filename from user
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            title="Save attendance records",
            initialname=f"attendance_{class_name}_{batch_name}_{datetime.now().strftime('%Y%m%d')}.csv"
        )
        
        if filename:
            records = self.get_attendance_records(class_name, batch_name)
            
            try:
                with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                    writer = csv.writer(csvfile)
                    writer.writerow(['Student Name', 'Student ID', 'Date', 'Time'])
                    writer.writerows(records)
                    
                messagebox.showinfo("Success", f"Records exported to {filename}")
                self.update_status("✅ Records exported successfully!", "#27ae60")
                
            except Exception as e:
                messagebox.showerror("Error", f"Failed to export records: {str(e)}")
                
    def show_statistics(self):
        """Show attendance statistics"""
        if not self.class_var.get() or not self.batch_var.get():
            messagebox.showerror("Error", "Please select class and batch!")
            return
            
        class_name = self.class_var.get()
        batch_name = self.batch_var.get()
        
        # Get statistics
        stats = self.get_attendance_statistics(class_name, batch_name)
        
        # Show statistics window
        stats_window = tk.Toplevel(self.root)
        stats_window.title(f"Statistics - {class_name} Batch {batch_name}")
        stats_window.geometry("400x300")
        stats_window.configure(bg="#2c3e50")
        
        tk.Label(stats_window, text="📈 Attendance Statistics", 
                font=("Arial", 18, "bold"), bg="#2c3e50", fg="#ecf0f1").pack(pady=20)
        
        # Statistics display
        stats_frame = tk.Frame(stats_window, bg="#34495e")
        stats_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        tk.Label(stats_frame, text=f"Total Students: {stats['total_students']}", 
                font=("Arial", 14), bg="#34495e", fg="#ecf0f1").pack(pady=10)
        tk.Label(stats_frame, text=f"Present Today: {stats['present_today']}", 
                font=("Arial", 14), bg="#34495e", fg="#ecf0f1").pack(pady=10)
        tk.Label(stats_frame, text=f"Absent Today: {stats['absent_today']}", 
                font=("Arial", 14), bg="#34495e", fg="#ecf0f1").pack(pady=10)
        tk.Label(stats_frame, text=f"Attendance Percentage: {stats['percentage']:.1f}%", 
                font=("Arial", 14), bg="#34495e", fg="#ecf0f1").pack(pady=10)
        
    def clear_fields(self):
        """Clear all input fields"""
        self.class_var.set("")
        self.batch_var.set("")
        self.student_name_var.set("")
        self.student_id_var.set("")
        self.update_status("🔄 Fields cleared", "#95a5a6")
        
    # Database helper methods
    def validate_inputs(self):
        """Validate input fields"""
        if not self.class_var.get():
            messagebox.showerror("Error", "Please select a class!")
            return False
        if not self.batch_var.get():
            messagebox.showerror("Error", "Please select a batch!")
            return False
        if not self.student_name_var.get().strip():
            messagebox.showerror("Error", "Please enter student name!")
            return False
        if not self.student_id_var.get().strip():
            messagebox.showerror("Error", "Please enter student ID!")
            return False
        return True
        
    def student_exists(self, student_id):
        """Check if student already exists"""
        try:
            cursor = self.connection.cursor()
            cursor.execute("SELECT id FROM students WHERE student_id = %s", (student_id,))
            return cursor.fetchone() is not None
        except Error as e:
            print(f"Error checking student existence: {e}")
            return False
            
    def save_student_to_db(self, name, student_id, class_name, batch_name, face_path):
        """Save student to database"""
        try:
            cursor = self.connection.cursor()
            query = """
            INSERT INTO students (name, student_id, class, batch, face_image_path)
            VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (name, student_id, class_name, batch_name, face_path))
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error saving student: {e}")
            self.connection.rollback()
            return False
            
    def get_students_by_class_batch(self, class_name, batch_name):
        """Get students by class and batch"""
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT student_id, name, face_image_path 
            FROM students 
            WHERE class = %s AND batch = %s
            """
            cursor.execute(query, (class_name, batch_name))
            return cursor.fetchall()
        except Error as e:
            print(f"Error getting students: {e}")
            return []
            
    def attendance_marked_today(self, student_id):
        """Check if attendance marked today"""
        try:
            cursor = self.connection.cursor()
            today = date.today()
            query = "SELECT id FROM attendance WHERE student_id = %s AND attendance_date = %s"
            cursor.execute(query, (student_id, today))
            return cursor.fetchone() is not None
        except Error as e:
            print(f"Error checking attendance: {e}")
            return False
            
    def save_attendance_to_db(self, student_id, class_name, batch_name):
        """Save attendance to database"""
        try:
            cursor = self.connection.cursor()
            now = datetime.now()
            today = now.date()
            current_time = now.time()
            
            query = """
            INSERT INTO attendance (student_id, class, batch, attendance_date, attendance_time)
            VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (student_id, class_name, batch_name, today, current_time))
            self.connection.commit()
            return True
        except Error as e:
            print(f"Error saving attendance: {e}")
            self.connection.rollback()
            return False
            
    def get_attendance_records(self, class_name, batch_name):
        """Get attendance records"""
        try:
            cursor = self.connection.cursor()
            query = """
            SELECT s.name, s.student_id, a.attendance_date, a.attendance_time
            FROM attendance a
            JOIN students s ON a.student_id = s.student_id
            WHERE a.class = %s AND a.batch = %s
            ORDER BY a.attendance_date DESC, a.attendance_time DESC
            """
            cursor.execute(query, (class_name, batch_name))
            return cursor.fetchall()
        except Error as e:
            print(f"Error getting records: {e}")
            return []
            
    def get_attendance_statistics(self, class_name, batch_name):
        """Get attendance statistics"""
        try:
            cursor = self.connection.cursor()
            
            # Total students
            cursor.execute("SELECT COUNT(*) FROM students WHERE class = %s AND batch = %s", 
                          (class_name, batch_name))
            total_students = cursor.fetchone()[0]
            
            # Present today
            today = date.today()
            cursor.execute("""
                SELECT COUNT(DISTINCT student_id) FROM attendance 
                WHERE class = %s AND batch = %s AND attendance_date = %s
            """, (class_name, batch_name, today))
            present_today = cursor.fetchone()[0]
            
            absent_today = total_students - present_today
            percentage = (present_today / total_students * 100) if total_students > 0 else 0
            
            return {
                'total_students': total_students,
                'present_today': present_today,
                'absent_today': absent_today,
                'percentage': percentage
            }
        except Error as e:
            print(f"Error getting statistics: {e}")
            return {'total_students': 0, 'present_today': 0, 'absent_today': 0, 'percentage': 0}
            
    def update_status(self, message, color):
        """Update status message"""
        self.status_label.configure(text=message, bg=color)
        self.root.update_idletasks()
        
    def on_closing(self):
        """Handle application closing"""
        try:
            if hasattr(self, 'connection') and self.connection.is_connected():
                self.connection.close()
        except:
            pass
        self.root.destroy()

def main():
    root = tk.Tk()
    app = SmartAttendanceSystem(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()

if __name__ == "__main__":
    main()
