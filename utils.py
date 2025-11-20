import os

ALLOWED_EXTENSIONS = ["log", "txt", "json"]
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

def is_allowed_file(filename):
    ext = filename.split(".")[-1].lower()
    return ext in ALLOWED_EXTENSIONS

def validate_file(uploaded_file):
    # 1. Check extension
    if not is_allowed_file(uploaded_file.name):
        return False, "Invalid file type. Only .log, .txt, .json allowed."

    # 2. Check size
    uploaded_file.seek(0, os.SEEK_END)
    size = uploaded_file.tell()
    uploaded_file.seek(0)

    if size > MAX_FILE_SIZE:
        return False, "File too large. Max 5MB allowed."

    # 3. Try reading content
    try:
        content = uploaded_file.read().decode("utf-8", errors="ignore")
    except:
        return False, "Unable to read file. Must be text."

    if len(content.strip()) == 0:
        return False, "File is empty."

    return True, content