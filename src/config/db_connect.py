import os
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error

load_dotenv()

def get_db_config() -> dict:
    host = os.getenv("MYSQL_HOST", "localhost")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER", "root")
    password = os.getenv("MYSQL_PASS", "")
    database = os.getenv("MYSQL_DB", "")

    if not database:
        raise ValueError("Missing MYSQL_DB in .env")

    return {
        "host": host,
        "port": port,
        "user": user,
        "password": password,
        "database": database,
    }

def get_conn():
    
    try:
        conn = mysql.connector.connect(**get_db_config())
        if not conn.is_connected():
            raise RuntimeError("MySQL connection created but not connected")
        return conn

    except Error as e:
        # MySQL-specific error
        raise RuntimeError(f"Failed to connect to MySQL: {e}") from e

    except Exception as e:
        # Other errors (env, type, ...)
        raise RuntimeError(f"Unexpected DB error: {e}") from e
