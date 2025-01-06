def validate_student_data(full_name, course, group_name):
    if not full_name or not course or not group_name:
        return False
    try:
        int(course)
        return True
    except ValueError:
        return False