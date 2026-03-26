import sqlite3

def init_db():
    conn = sqlite3.connect('db.sqlite3')
    cursor = conn.cursor()

    # 1. Drop existing tables to refresh schema
    cursor.execute('DROP TABLE IF EXISTS students_table')
    cursor.execute('DROP TABLE IF EXISTS faculty_table')
    cursor.execute('DROP TABLE IF EXISTS subjects_table')

    # 2. Create Subjects Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS subjects_table (
        subject_name TEXT NOT NULL,
        subject_code TEXT PRIMARY KEY
    );
    ''')

    # 3. Create Faculty Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS faculty_table (
        names TEXT NOT NULL,
        phonenumber TEXT,
        designation TEXT,
        dealingsubjectcode TEXT,
        location TEXT,
        FOREIGN KEY (dealingsubjectcode) REFERENCES subjects_table(subject_code)
    );
    ''')

    # 4. Create Students Table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS students_table (
        name TEXT NOT NULL,
        rollno TEXT PRIMARY KEY,
        activebacklogs INTEGER DEFAULT 0,
        studyingyear INTEGER,
        section TEXT CHECK(section IN ('A', 'B', 'C')),
        previoussemresult REAL,
        cgpa REAL,
        location TEXT,
        -- Auto-calculate eligibility: CGPA > 7.5 AND 0 backlogs
        eligibleforplacements TEXT GENERATED ALWAYS AS (
            CASE WHEN cgpa > 7.5 AND activebacklogs = 0 THEN 'Yes' ELSE 'No' END
        ) VIRTUAL
    );
    ''')

    # Insert Subjects
    subjects_data = [
        ('advanced data structures', '001'),
        ('cloud computing', '002'),
        ('reinforcement learning', '003'),
        ('machine learning', '004'),
        ('deep learning', '005'),
        ('marketing management', '006'),
        ('soft skills', '007'),
        ('Data structures and algorithms', '008')
    ]
    cursor.executemany('INSERT OR IGNORE INTO subjects_table VALUES (?, ?)', subjects_data)

    # Insert Faculty
    faculty_data = [
        ('Dr.A.Radha Krishna', '9440614466', 'Head of the AIML dept', '005', 'Kakinada'),
        ('Mrs.L.Yamuna', '8519997240', 'Assistant professor of aiml dept', '001', 'Rajahmundry'),
        ('Mrs.G.V.Rajeswari', '8142767655', 'Assistant professor of aiml dept', '004', 'Chennai'),
        ('Mr. Janardhan rao', '9951754388', 'Training and placement officer', '008', 'Pune'),
        ('Mrs. Teja sri', '9876545678', 'Assistant professoor of aiml dept', '002', 'Hyderabad'),
        ('Mrs.Srujana Jyoti', '9347277603', 'Assistant professor of aiml dept', '003', 'Kakinada'),
    ]
    cursor.executemany('INSERT OR IGNORE INTO faculty_table VALUES (?, ?, ?, ?, ?)', faculty_data)

    # Insert 10 Students
    students_data = [
        ('Alice Smith', '20A101', 0, 3, 'A', 8.5, 8.8, 'Hyderabad'),
        ('Bob Johnson', '20A102', 1, 3, 'B', 6.5, 7.2, 'Delhi'),
        ('Charlie Brown', '20A103', 0, 3, 'C', 9.0, 9.1, 'Hyderabad'),
        ('David Lee', '20A104', 2, 3, 'A', 5.5, 6.8, 'Mumbai'),
        ('Eva Davis', '20A105', 0, 3, 'B', 8.0, 7.9, 'Chennai'),
        ('Frank Wilson', '20A106', 0, 3, 'C', 7.5, 7.6, 'Kolkata'),
        ('Grace Miller', '20A107', 3, 3, 'A', 4.5, 5.9, 'Hyderabad'),
        ('Henry Taylor', '20A108', 0, 3, 'B', 8.2, 8.4, 'Pune'),
        ('Ivy Anderson', '20A109', 1, 3, 'C', 7.0, 7.1, 'Hyderabad'),
        ('Jack Thomas', '20A110', 0, 3, 'A', 8.8, 8.9, 'Ahmedabad'),
        ('Mouni Sri Yalla', '22A31A4223', 0, 4, 'A', 8.9, 9.0, 'Kakinada'),
    ]
    cursor.executemany('''
    INSERT OR IGNORE INTO students_table (name, rollno, activebacklogs, studyingyear, section, previoussemresult, cgpa, location)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', students_data)

    conn.commit()
    conn.close()
    print("Database initialized successfully with sample data.")

if __name__ == '__main__':
    init_db()
