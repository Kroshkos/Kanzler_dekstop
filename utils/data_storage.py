import sqlite3

def create_database():
    connection = sqlite3.connect('students.db')
    cursor = connection.cursor()

    # Создание таблицы студентов
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        full_name TEXT NOT NULL,
        course INTEGER NOT NULL,
        group_number TEXT NOT NULL,
        position TEXT NOT NULL
    )
    ''')
    connection.commit()
    connection.close()

if __name__ == "__main__":
    create_database()

