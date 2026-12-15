
const API_URL = "http://13.61.144.254:5000";

const employeeTable = document.getElementById("employeeTable");
const message = document.getElementById("message");

const employeeForm = document.getElementById("employeeForm");
const editSection = document.getElementById("editSection");
const editEmployeeForm = document.getElementById("editEmployeeForm");
const cancelEditButton = document.getElementById("cancelEditButton");


async function loadEmployees() {
    try {
        message.textContent = "Loading employees...";

        const response = await fetch(`${API_URL}/employees`);

        if (!response.ok) {
            throw new Error("Failed to load employees");
        }

        const employees = await response.json();
        employeeTable.replaceChildren();

        employees.forEach(employee => {
            const row = document.createElement("tr");

            const values = [
                employee.id,
                employee.name,
                employee.department,
                employee.email,
                `₹${Number(employee.salary).toLocaleString("en-IN")}`
            ];

            values.forEach(value => {
                const cell = document.createElement("td");
                cell.textContent = value;
                row.appendChild(cell);
            });

            const actionCell = document.createElement("td");

            const editButton = document.createElement("button");
            editButton.type = "button";
            editButton.textContent = "Edit";
            editButton.addEventListener("click", () => editEmployee(employee));

            const deleteButton = document.createElement("button");
            deleteButton.type = "button";
            deleteButton.className = "delete-btn";
            deleteButton.textContent = "Delete";
            deleteButton.addEventListener(
                "click",
                () => deleteEmployee(employee.id)
            );

            actionCell.append(editButton, deleteButton);
            row.appendChild(actionCell);
            employeeTable.appendChild(row);
        });

        message.textContent = `${employees.length} employee(s) found.`;

    } catch (error) {
        console.error(error);
        message.textContent = "Could not connect to backend.";
    }
}


// ADD EMPLOYEE
employeeForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const employee = {
        name: document.getElementById("name").value.trim(),
        department: document.getElementById("department").value.trim(),
        email: document.getElementById("email").value.trim(),
        salary: document.getElementById("salary").value
    };

    try {
        const response = await fetch(`${API_URL}/employees`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(employee)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Failed to add employee");
        }

        alert("Employee added successfully!");
        employeeForm.reset();
        await loadEmployees();

    } catch (error) {
        console.error(error);
        alert(error.message || "Failed to add employee.");
    }
});


// OPEN EDIT FORM
function editEmployee(employee) {
    document.getElementById("editEmployeeId").value = employee.id;
    document.getElementById("editName").value = employee.name;
    document.getElementById("editDepartment").value = employee.department;
    document.getElementById("editEmail").value = employee.email;
    document.getElementById("editSalary").value = employee.salary;

    editSection.hidden = false;
    editSection.scrollIntoView({ behavior: "smooth", block: "start" });
}


// SAVE UPDATED EMPLOYEE
editEmployeeForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const id = document.getElementById("editEmployeeId").value;

    const updatedEmployee = {
        name: document.getElementById("editName").value.trim(),
        department: document.getElementById("editDepartment").value.trim(),
        email: document.getElementById("editEmail").value.trim(),
        salary: document.getElementById("editSalary").value
    };

    try {
        const response = await fetch(`${API_URL}/employees/${id}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(updatedEmployee)
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Failed to update employee");
        }

        alert("Employee updated successfully!");

        editEmployeeForm.reset();
        editSection.hidden = true;

        await loadEmployees();

    } catch (error) {
        console.error(error);
        alert(error.message || "Failed to update employee.");
    }
});


// CANCEL EDIT
cancelEditButton.addEventListener("click", function() {
    editEmployeeForm.reset();
    editSection.hidden = true;
});


// DELETE EMPLOYEE
async function deleteEmployee(id) {
    const confirmed = confirm(
        "Are you sure you want to delete this employee?"
    );

    if (!confirmed) return;

    try {
        const response = await fetch(`${API_URL}/employees/${id}`, {
            method: "DELETE"
        });

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || "Delete failed");
        }

        alert("Employee deleted.");
        await loadEmployees();

    } catch (error) {
        console.error(error);
        alert(error.message || "Failed to delete employee.");
    }
}


// LOAD EMPLOYEES WHEN PAGE OPENS
loadEmployees();

