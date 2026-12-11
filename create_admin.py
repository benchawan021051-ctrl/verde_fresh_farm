
import pymysql
from werkzeug.security import generate_password_hash

username = "GM"
password = "123456"
password_hash = generate_password_hash(password)

conn = pymysql.connect(
    host="localhost",
    user="root",
    password="",
    database="verde_fresh_from_farm",
    charset="utf8mb4"
)

try:
    with conn.cursor() as cursor:
        cursor.execute("""
            INSERT INTO admins (username, password_hash)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
            password_hash = VALUES(password_hash)
        """, (username, password_hash))

    conn.commit()
    print("สร้างบัญชีผู้ดูแลระบบสำเร็จ!")

finally:
    conn.close()
