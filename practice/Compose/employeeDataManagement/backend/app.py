from decimal import Decimal, InvalidOperation
import os
import time

from flask import Flask, jsonify, request
from flask_cors import CORS
import mysql.connector


app = Flask(__name__)
CORS(app)  # Keep for the current frontend setup; can be removed after Nginx proxying.


DB_HOST = os.getenv("DB_HOST", "database")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "devopsroot")
DB_NAME = os.getenv("DB_NAME", "employee_db")


def get_db_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
    )


def wait_for_database():
    for attempt in range(20):
        try:
            connection = get_db_connection()
            connection.close()
            print("Database connection successful")
            return
        except mysql.connector.Error as error:
            print(f"Database not ready: {error}")
            print(f"Retrying... ({attempt + 1}/20)")
            time.sleep(3)

    raise RuntimeError("Could not connect to database after 20 attempts")


def validate_employee_data(data):
    """Validate and normalize the four employee fields used by POST and PUT."""
    if not isinstance(data, dict):
        return None, "Request body must be a JSON object"

    name = data.get("name")
    department = data.get("department")
    email = data.get("email")
    salary = data.get("salary")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (name, department, email)
    ) or salary is None or str(salary).strip() == "":
        return None, "All fields are required"

    try:
        salary_value = Decimal(str(salary))
        if not salary_value.is_finite() or salary_value < 0:
            raise InvalidOperation
    except (InvalidOperation, ValueError):
        return None, "Salary must be a valid non-negative number"

    return {
        "name": name.strip(),
        "department": department.strip(),
        "email": email.strip(),
        "salary": salary_value,
    }, None


@app.route("/")
def home():
    return jsonify({
        "application": "Employee Management API",
        "version": "1.0",
        "status": "running",
    })


@app.route("/health")
def health():
    # This checks both the Flask process and its database connectivity.
    connection = None
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        return jsonify({"status": "healthy", "database": "connected"}), 200
    except mysql.connector.Error:
        app.logger.exception("Health check failed: database unavailable")
        return jsonify({"status": "unhealthy", "database": "unavailable"}), 503
    finally:
        if connection is not None and connection.is_connected():
            connection.close()


@app.route("/employees", methods=["GET"])
def get_employees():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, name, department, email, salary FROM employees ORDER BY id"
        )
        employees = cursor.fetchall()
        return jsonify(employees), 200
    finally:
        cursor.close()
        connection.close()


@app.route("/employees", methods=["POST"])
def add_employee():
    employee, error = validate_employee_data(request.get_json(silent=True))
    if error:
        return jsonify({"error": error}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO employees (name, department, email, salary)
            VALUES (%s, %s, %s, %s)
            """,
            (
                employee["name"],
                employee["department"],
                employee["email"],
                employee["salary"],
            ),
        )
        connection.commit()
        new_id = cursor.lastrowid
        return jsonify({
            "message": "Employee added successfully",
            "id": new_id,
        }), 201
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


@app.route("/employees/<int:employee_id>", methods=["PUT"])
def update_employee(employee_id):
    """Update an existing employee using the employee's database ID."""
    employee, error = validate_employee_data(request.get_json(silent=True))
    if error:
        return jsonify({"error": error}), 400

    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE employees
            SET name = %s, department = %s, email = %s, salary = %s
            WHERE id = %s
            """,
            (
                employee["name"],
                employee["department"],
                employee["email"],
                employee["salary"],
                employee_id,
            ),
        )

        # MySQL may report zero changed rows when the submitted values are
        # identical to the existing values. Check existence before returning 404.
        if cursor.rowcount == 0:
            cursor.execute("SELECT id FROM employees WHERE id = %s", (employee_id,))
            employee_exists = cursor.fetchone() is not None
            if not employee_exists:
                connection.rollback()
                return jsonify({"error": "Employee not found"}), 404

        connection.commit()
        return jsonify({
            "message": "Employee updated successfully",
            "id": employee_id,
        }), 200
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


@app.route("/employees/<int:employee_id>", methods=["DELETE"])
def delete_employee(employee_id):
    connection = get_db_connection()
    cursor = connection.cursor()
    try:
        cursor.execute(
            "DELETE FROM employees WHERE id = %s",
            (employee_id,),
        )
        connection.commit()

        if cursor.rowcount == 0:
            return jsonify({"error": "Employee not found"}), 404

        return jsonify({"message": "Employee deleted successfully"}), 200
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()


if __name__ == "__main__":
    wait_for_database()
    app.run(host="0.0.0.0", port=5000)
