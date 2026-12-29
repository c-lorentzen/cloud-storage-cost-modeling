# Honors Independent Study Project - College Algebra
# Program description: Establish and verify the MySQL database connection.

import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

# Get the project root directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent


def get_connection():
    """ Establish and return a connection to the MySQL database. """

    # Load credentials only when a database connection is requested
    load_dotenv(PROJECT_ROOT / ".env", override=True, interpolate=False)

    # Connect to MySQL using environment variables
    connection = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )

    return connection


def main():
    """ Verify the database connection and display connection information. """

    connection = None

    try:
        # Establish the database connection
        connection = get_connection()

        # Execute a query to verify the user and database
        with connection.cursor() as cursor:
            cursor.execute("SELECT CURRENT_USER(), DATABASE()")
            user, database = cursor.fetchone()

        # Display connection information
        print("Database connection successful.")
        print(f"User: {user}")
        print(f"Database: {database}")

    except (mysql.connector.Error, ValueError) as error:
        print(f"Database connection error: {error}")
        return 1

    finally:
        # Close the connection if it was established
        if connection is not None:
            connection.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())