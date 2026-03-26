import sqlite3
import json
import os
from dotenv import load_dotenv
import google.generativeai as genai
from google.generativeai.types import FunctionDeclaration, Tool
import google.ai.generativelanguage as glm
import requests

# -------------------------------------------------------
# Load environment variables
# -------------------------------------------------------
load_dotenv()
genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
WEATHER_API_KEY = os.getenv("WEATHER_API_KEY")


# Define absolute database path
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'db.sqlite3')

# -------------------------------------------------------
# 1. Database Functions
# -------------------------------------------------------
def update_student_cgpa(rollno: str, new_cgpa: float):
    """Update a student's CGPA by their roll number."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("UPDATE students_table SET cgpa = ? WHERE rollno = UPPER(?)", (new_cgpa, rollno))
    changes = conn.total_changes
    conn.commit()
    conn.close()
    return {"status": "success", "rows_updated": changes} if changes > 0 else {"error": "Student not found"}

def get_class_statistics():
    """Calculate average CGPA and total backlogs across the whole college."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT AVG(cgpa), SUM(activebacklogs), COUNT(*) FROM students_table")
    avg_cgpa, total_backlogs, total_students = cursor.fetchone()
    conn.close()
    return {
        "average_cgpa": round(avg_cgpa, 2),
        "total_backlogs": total_backlogs,
        "total_students": total_students
    }


def get_student_details(rollno: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, rollno, activebacklogs, studyingyear, section, previoussemresult, cgpa, location, eligibleforplacements FROM students_table WHERE rollno=UPPER(?)", (rollno,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "name": row[0], "rollno": row[1], "activebacklogs": row[2],
            "studyingyear": row[3], "section": row[4],
            "previoussemresult": row[5], "cgpa": row[6],
            "location": row[7], "eligibleforplacements": row[8]
        }
    return None


def check_placement_eligibility(rollno: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT eligibleforplacements FROM students_table WHERE rollno=UPPER(?)", (rollno,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else "Student not found"


def get_student_cgpa(rollno: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT cgpa FROM students_table WHERE rollno=UPPER(?)", (rollno,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else "Not found"


def get_subjects_list():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT subject_name, subject_code FROM subjects_table")
    rows = cursor.fetchall()
    conn.close()
    return [{"subject_name": r[0], "subject_code": r[1]} for r in rows]


def get_faculty_by_subject(subject_code: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT names, location FROM faculty_table WHERE dealingsubjectcode=?", (subject_code,))
    rows = cursor.fetchall()
    conn.close()
    return [{"name": row[0], "location": row[1]} for row in rows]


def get_all_faculty():
    """Return all faculty members with their full details."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT f.names, f.phonenumber, f.designation, f.location, f.dealingsubjectcode, s.subject_name
        FROM faculty_table f
        LEFT JOIN subjects_table s ON f.dealingsubjectcode = s.subject_code
    """)
    rows = cursor.fetchall()
    conn.close()
    return [
        {
            "name": r[0], "phone": r[1], "designation": r[2],
            "location": r[3], "subject_code": r[4], "subject_name": r[5]
        }
        for r in rows
    ]


def search_faculty_by_keyword(keyword: str):
    """Search faculty by name or designation keyword (case-insensitive partial match)."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    pattern = f"%{keyword}%"
    cursor.execute("""
        SELECT f.names, f.phonenumber, f.designation, f.location, f.dealingsubjectcode, s.subject_name
        FROM faculty_table f
        LEFT JOIN subjects_table s ON f.dealingsubjectcode = s.subject_code
        WHERE LOWER(f.names) LIKE LOWER(?) OR LOWER(f.designation) LIKE LOWER(?)
    """, (pattern, pattern))
    rows = cursor.fetchall()
    conn.close()
    if not rows:
        return {"message": f"No faculty found matching '{keyword}'"}
    return [
        {
            "name": r[0], "phone": r[1], "designation": r[2],
            "location": r[3], "subject_code": r[4], "subject_name": r[5]
        }
        for r in rows
    ]


def get_students_by_section(section: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT name, rollno, location FROM students_table WHERE section=UPPER(?)", (section,))
    rows = cursor.fetchall()
    conn.close()
    return [{"name": r[0], "rollno": r[1], "location": r[2]} for r in rows]

def get_weather(city: str):
    """Fetch current weather for a city using OpenWeather API."""
    if not WEATHER_API_KEY:
        return {"error": "Weather API key not configured."}
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        if int(data.get("cod", 0)) != 200:
            return {"error": f"City '{city}' not found. API message: {data.get('message', 'unknown')}"}
        return {
            "city": data["name"],
            "country": data["sys"]["country"],
            "temperature_celsius": data["main"]["temp"],
            "feels_like_celsius": data["main"]["feels_like"],
            "humidity_percent": data["main"]["humidity"],
            "condition": data["weather"][0]["main"],
            "description": data["weather"][0]["description"],
            "wind_speed_mps": data["wind"]["speed"]
        }
    except Exception as e:
        return {"error": f"Failed to fetch weather: {str(e)}"}


# -------------------------------------------------------
# 2. Tool Dispatcher
# -------------------------------------------------------

def handle_tool_call(tool_name: str, arguments: dict):
    if tool_name == "get_student_details":
        return get_student_details(arguments.get("rollno"))
    elif tool_name == "check_placement_eligibility":
        return check_placement_eligibility(arguments.get("rollno"))
    elif tool_name == "get_student_cgpa":
        return get_student_cgpa(arguments.get("rollno"))
    elif tool_name == "get_subjects_list":
        return get_subjects_list()
    elif tool_name == "get_faculty_by_subject":
        return get_faculty_by_subject(arguments.get("subject_code"))
    elif tool_name == "get_students_by_section":
        return get_students_by_section(arguments.get("section"))
    elif tool_name == "get_weather":
        return get_weather(arguments.get("city"))
    elif tool_name == "get_all_faculty":
        return get_all_faculty()
    elif tool_name == "search_faculty_by_keyword":
        return search_faculty_by_keyword(arguments.get("keyword"))
    else:
        return {"error": f"Unknown tool: {tool_name}"}


# -------------------------------------------------------
# 3. Tool Declarations for Gemini
# -------------------------------------------------------


fn_update_student_cgpa = FunctionDeclaration(
    name="update_student_cgpa",
    description="Update the CGPA of an existing student.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "rollno": {"type": "STRING", "description": "Student roll number"},
            "new_cgpa": {"type": "NUMBER", "description": "The new CGPA value (e.g., 9.2)"}
        },
        "required": ["rollno", "new_cgpa"]
    }
)

fn_get_class_statistics = FunctionDeclaration(
    name="get_class_statistics",
    description="Get overall academic statistics like average CGPA and total backlog count.",
    parameters={"type": "OBJECT", "properties": {}}
)


fn_get_student_details = FunctionDeclaration(
    name="get_student_details",
    description="Get complete student details (name, CGPA, section, backlogs, location/city, placement eligibility) using roll number.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "rollno": {"type": "STRING", "description": "The student roll number"}
        },
        "required": ["rollno"]
    }
)

fn_check_placement_eligibility = FunctionDeclaration(
    name="check_placement_eligibility",
    description="Check if a student is eligible for campus placements using their roll number.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "rollno": {"type": "STRING", "description": "The student roll number"}
        },
        "required": ["rollno"]
    }
)

fn_get_student_cgpa = FunctionDeclaration(
    name="get_student_cgpa",
    description="Get the CGPA of a student using their roll number.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "rollno": {"type": "STRING", "description": "The student roll number"}
        },
        "required": ["rollno"]
    }
)

fn_get_subjects_list = FunctionDeclaration(
    name="get_subjects_list",
    description="Get a list of all available subjects with their subject codes.",
    parameters={
        "type": "OBJECT",
        "properties": {}
    }
)

fn_get_faculty_by_subject = FunctionDeclaration(
    name="get_faculty_by_subject",
    description="Get a list of faculty members teaching a subject identified by subject code. Includes their location/city.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "subject_code": {"type": "STRING", "description": "The subject code (e.g. 001, 004)"}
        },
        "required": ["subject_code"]
    }
)

fn_get_students_by_section = FunctionDeclaration(
    name="get_students_by_section",
    description="Get all students in a given section (A, B, or C). Includes their locations.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "section": {"type": "STRING", "description": "Section name: A, B, or C"}
        },
        "required": ["section"]
    }
)

fn_get_weather = FunctionDeclaration(
    name="get_weather",
    description="Get current weather for a specific city.",
    parameters={
        "type": "OBJECT",
        "properties": {
            "city": {"type": "STRING", "description": "Name of the city (e.g., Hyderabad, Mumbai)"}
        },
        "required": ["city"]
    }
)

fn_get_all_faculty = FunctionDeclaration(
    name="get_all_faculty",
    description="Get complete list of all faculty members with their name, phone, designation, location, and subject they teach.",
    parameters={
        "type": "OBJECT",
        "properties": {}
    }
)

fn_search_faculty_by_keyword = FunctionDeclaration(
    name="search_faculty_by_keyword",
    description=(
        "Search for faculty by name or designation keyword. "
        "Use this when the user asks about 'head of department', 'head of aiml', a specific teacher's name, "
        "or any faculty role/title. Supports partial, case-insensitive matching."
    ),
    parameters={
        "type": "OBJECT",
        "properties": {
            "keyword": {
                "type": "STRING",
                "description": "Name or designation keyword to search for, e.g. 'head', 'Radha', 'placement officer'"
            }
        },
        "required": ["keyword"]
    }
)

student_tools = Tool(function_declarations=[
    fn_get_student_details,
    fn_check_placement_eligibility,
    fn_get_student_cgpa,
    fn_get_subjects_list,
    fn_get_faculty_by_subject,
    fn_get_students_by_section,
    fn_get_weather,
    fn_get_all_faculty,
    fn_search_faculty_by_keyword
])

# Initialize Gemini model with tools
model = genai.GenerativeModel("gemini-2.5-flash", tools=[student_tools])


# -------------------------------------------------------
# 4. Chat Function
# -------------------------------------------------------

def chat(user_query: str) -> str:
    """
    Process a user query:
    1. Send query to LLM
    2. If LLM decides to call a tool → execute → send result back.
       (Repeat if it chains another tool call)
    3. Return everything as a JSON string when LLM gives final text
    """
    chat_session = model.start_chat()

    # Step 1: Send user message to LLM
    response = chat_session.send_message(user_query)

    llm_decisions = []
    system_outputs = []

    # Loop to handle multiple tool calls (e.g. get student -> get weather)
    while True:
        fc = None
        for part in response.parts:
            if part.function_call.name:
                fc = part.function_call
                break

        if fc:
            tool_name = fc.name
            arguments = {k: v for k, v in fc.args.items()}

            # Execute the tool
            system_output = handle_tool_call(tool_name, arguments)
            
            # Record the trace
            llm_decisions.append({"name": tool_name, "arguments": arguments})
            system_outputs.append(system_output)

            # Send tool result back to LLM
            tool_response_part = glm.Part(
                function_response=glm.FunctionResponse(
                    name=tool_name,
                    response={"result": system_output}
                )
            )
            response = chat_session.send_message(tool_response_part)
        else:
            # No more tool calls, we have the final text response
            break

    if llm_decisions:
        result = {
            "llm_decision": llm_decisions[-1], # keep original format for the frontend (shows last tool)
            "all_tool_calls": llm_decisions,
            "system_execution_output": system_outputs[-1],
            "final_response": response.text
        }
        return json.dumps(result, indent=2)
    else:
        # No tool call needed — direct answer
        return json.dumps({
            "llm_decision": "No tool call required",
            "final_response": response.text
        }, indent=2)


# -------------------------------------------------------
# 5. Main (test queries)
# -------------------------------------------------------

if __name__ == "__main__":
    queries = [
        "Is roll number 22A31A4223 eligible for placements?",
        "What is the CGPA of student 20A101?",
        "List all students in section A",
        "What subjects are available?",
        "Who teaches subject with code 005?",
        "Give me full details of student 20A103",
        "What is the capital of France?",  # No tool needed
    ]

    for q in queries:
        print(f"\n{'='*60}")
        print(f"👤 User: {q}")
        print(f"{'='*60}")
        result = chat(q)
        print(result)
