import os
from dotenv import load_dotenv
import mysql.connector

load_dotenv()  


MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))         
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASS = os.getenv("MYSQL_PASS", "")
MYSQL_DB   = os.getenv("MYSQL_DB", "")

if not MYSQL_DB:
    raise ValueError("Missing MYSQL_DB in .env")

try:
    conn = mysql.connector.connect(
        host=MYSQL_HOST,
        port=MYSQL_PORT,
        user=MYSQL_USER,
        password=MYSQL_PASS,
        database=MYSQL_DB,
    )

    print("connecting mysql successfully")
    cur = conn.cursor()

    cur.execute("SELECT DATABASE();")
    print("Database:", cur.fetchone()[0])

    cur.close()
    conn.close()

except mysql.connector.Error as e:
    print("connecting mysql unsuccessfully")
    print("error:", e)
