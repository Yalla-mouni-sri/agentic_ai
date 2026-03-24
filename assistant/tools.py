tools = [

    {
        "name": "get_student_details",
        "description": "Get complete student details using roll number",
        "parameters": {
            "type": "object",
            "properties": {
                "rollno": {"type": "string"}
            },
            "required": ["rollno"]
        }
    },

    {
        "name": "check_placement_eligibility",
        "description": "Check if a student is eligible for placements",
        "parameters": {
            "type": "object",
            "properties": {
                "rollno": {"type": "string"}
            },
            "required": ["rollno"]
        }
    },

    {
        "name": "get_student_cgpa",
        "description": "Get CGPA of a student",
        "parameters": {
            "type": "object",
            "properties": {
                "rollno": {"type": "string"}
            },
            "required": ["rollno"]
        }
    },

    {
        "name": "get_subjects_list",
        "description": "Get all available subjects",
        "parameters": {
            "type": "object",
            "properties": {}
        }
    },

    {
        "name": "get_faculty_by_subject",
        "description": "Get faculty teaching a subject using subject code",
        "parameters": {
            "type": "object",
            "properties": {
                "subject_code": {"type": "string"}
            },
            "required": ["subject_code"]
        }
    },

    {
        "name": "get_students_by_section",
        "description": "Get all students in a section",
        "parameters": {
            "type": "object",
            "properties": {
                "section": {"type": "string"}
            },
            "required": ["section"]
        }
    }

]