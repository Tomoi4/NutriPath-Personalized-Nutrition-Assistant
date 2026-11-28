"""Read-only connection check; credentials come from the environment."""
from src.nutrition.database import get_connection


def main():
    connection = get_connection()
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT DATABASE() AS db, CURRENT_USER() AS account")
            result = cursor.fetchone()
            print("Connection successful:", result["db"], result["account"])
    finally:
        connection.close()


if __name__ == "__main__":
    main()
