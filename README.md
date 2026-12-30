# IT Device Loan System

## Project Overview

The IT Device Loan System is a web application that manages device loans between the IT department and other departments.

Department users can request new devices, report faulty devices, and return devices. IT officers review requests, manage inventory, and complete approved requests.

All device balances are calculated from stock movements instead of storing balance values directly in the database.

## Technologies Used

- Python 3
- Flask
- MySQL
- HTML
- CSS
- JavaScript
- RESTful API
- Postman
- Git and GitHub

## User Roles

### Department User

- Register and log in.
- Submit new device requests.
- Report faulty devices.
- Submit device handback requests.
- View department requests.
- Edit or cancel pending requests.
- View devices held by the department.
- Provide handover signatures.

### IT Officer

- Log in to the system.
- View requests from all departments.
- Approve or reject pending requests.
- Complete approved requests.
- Add, edit, and deactivate devices.
- Record stock receipts.
- Monitor inventory and low stock devices.
- Provide handback signatures.
- View reports and statistics.

## Request Types

| Request Type | Description |
|---|---|
| NEW_DEVICE | Request devices from the IT department. |
| FAULT_REPORT | Report a problem with a device held by the department. |
| HANDBACK | Return devices to the IT department. |

The department dashboard provides three separate request forms for new device requests, fault reports, and device handbacks.

## Request Lifecycle

Requests follow one of the following paths:

- PENDING → APPROVED → COMPLETED
- PENDING → REJECTED
- PENDING → CANCELLED

Only pending requests can be edited or cancelled.

Every status change is recorded in the request history with the responsible user and timestamp.

## Stock Movement Types

| Movement | Store Balance | Department Balance |
|---|---|---|
| RECEIPT | Increase | No change |
| ISSUE | Decrease | Increase |
| HANDBACK | Increase | Decrease |
| WRITE_OFF | No change | Decrease |
| REPAIRED | No change | No change |

REPAIRED is a completion action and does not create a stock movement.

### Balance Calculation

Store balance:

    RECEIPT + HANDBACK - ISSUE

Department balance:

    ISSUE - HANDBACK - WRITE_OFF

Balances are calculated from the movements table.

Approved requests reserve available quantities without changing the actual stock balance.

Database transactions and row locking are used to prevent conflicting request approvals and stock operations.

A device is considered low in stock when its store balance is less than or equal to its minimum spare level.

Low stock statistics and inventory filters include both active and inactive devices. Stock receipts are only allowed for active devices.

## Handover Signatures

The application provides a signature pad that supports mouse and touch input.

- Signatures are saved as PNG files.
- The database stores the file path, size, checksum, signer, and timestamp.
- Empty and invalid signatures are rejected.
- The maximum signature size is 300 KB.
- Saved signatures cannot be replaced or deleted through the API.
- Approved requests require a valid signature before completion.

Department users sign new device and fault requests, while IT officers sign handback requests.

## Database

The MySQL database contains eight tables:

| Table | Purpose |
|---|---|
| roles | Stores user roles. |
| departments | Stores department information. |
| users | Stores user accounts. |
| devices | Stores device information. |
| requests | Stores department requests. |
| request_history | Records request status changes. |
| movements | Records stock movements. |
| signatures | Stores signature information. |

The following departments are created during database setup:

- Human Resources
- Finance
- Marketing
- Operations

The database uses primary keys, foreign keys, unique constraints, and validation constraints.

Database connections use UTC, while request date filters use Saudi Arabia local time (UTC+3).

## Project Structure

```text
it-device-loan-system/
│
├── app.py
├── db.py
├── utils.py
├── stock.py
├── create_it_officer.py
├── schema.sql
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── routes/
│   ├── auth.py
│   ├── devices.py
│   ├── it_officer.py
│   ├── movements.py
│   ├── pages.py
│   ├── reports.py
│   ├── requests.py
│   └── signatures.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── department_dashboard.html
│   ├── it_dashboard.html
│   ├── request_details.html
│   └── reports.html
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       ├── login.js
│       ├── register.js
│       ├── department.js
│       ├── it_dashboard.js
│       ├── request_details.js
│       └── reports.js
│
└── screenshots/
```

The uploads directory is created automatically for signature storage and is excluded from version control.

## Installation and Setup

### 1. Prerequisites

Make sure the following tools are installed:

- Python 3
- MySQL Server
- MySQL Workbench
- Git

### 2. Clone the Repository

```bash
git clone https://github.com/bandar-almuraykhi/it-device-loan-system.git
```

```bash
cd it-device-loan-system
```

### 3. Create a Virtual Environment

```powershell
python -m venv venv
```

Activate the virtual environment on Windows:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

Update the `.env` file with your database credentials and a secure secret key.

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=it_device_loan_db
SECRET_KEY=your_secret_key
```

The `.env` file is excluded from Git to protect sensitive information.

### 6. Set Up the Database

1. Open MySQL Workbench.
2. Connect to your MySQL Server.
3. Open the `schema.sql` file.
4. Execute the SQL script.

The script creates the database, tables, roles, and departments.

**Warning:** Running the schema again drops and recreates the application tables. Existing application data will be deleted.

### 7. Create an IT Officer Account

Run the following command:

```powershell
python create_it_officer.py
```

Enter a password when prompted.

The IT officer email is:

```text
it@example.com
```

Department users can create their own accounts through the registration page.

### 8. Run the Application

```powershell
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

The Flask development server is intended for local development and testing.

## API Endpoints

The application uses JSON for API requests and responses, except when returning saved signature images.

### API Response Format

Successful JSON responses follow a consistent structure:

```json
{
    "success": true,
    "data": {
        "message": "Request completed successfully"
    }
}
```

Error responses follow this structure:

```json
{
    "success": false,
    "error": "Request not found"
}
```

The API returns appropriate HTTP status codes. Successful signature image responses are returned as PNG files instead of JSON.

### Authentication

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/auth/register | Public |
| POST | /api/auth/login | Public |
| POST | /api/auth/logout | Authenticated |
| GET | /api/auth/me | Authenticated |
| GET | /api/auth/departments | Public |

### Device Management

| Method | Endpoint | Access |
|---|---|---|
| GET | /api/devices | Authenticated |
| GET | /api/devices/{id} | Authenticated |
| POST | /api/devices | IT Officer |
| PUT | /api/devices/{id} | IT Officer |
| DELETE | /api/devices/{id} | IT Officer |

The DELETE device endpoint deactivates the device instead of permanently deleting it.

### Stock Management

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/movements/receipt | IT Officer |
| GET | /api/movements/store | IT Officer |
| GET | /api/movements/department | Department User |

### Department Requests

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/requests | Department User |
| GET | /api/requests | Department User |
| GET | /api/requests/{id} | Authorized User |
| PUT | /api/requests/{id} | Department User |
| DELETE | /api/requests/{id} | Department User |

The DELETE request endpoint cancels a pending request instead of permanently deleting it.

### IT Officer Request Management

| Method | Endpoint | Access |
|---|---|---|
| GET | /api/it/requests | IT Officer |
| PUT | /api/it/requests/{id}/approve | IT Officer |
| PUT | /api/it/requests/{id}/reject | IT Officer |
| PUT | /api/it/requests/{id}/complete-new | IT Officer |
| PUT | /api/it/requests/{id}/complete-fault | IT Officer |
| PUT | /api/it/requests/{id}/complete-handback | IT Officer |

Supported request filters:

- request_type
- status
- department_id
- date_from
- date_to

### Signatures

| Method | Endpoint | Access |
|---|---|---|
| POST | /api/signatures/{id} | Authorized Signer |
| GET | /api/signatures/{id} | Authorized User |
| PUT | /api/signatures/{id} | Authorized User |
| PATCH | /api/signatures/{id} | Authorized User |
| DELETE | /api/signatures/{id} | Authorized User |

PUT, PATCH, and DELETE return a conflict response when an authorized user attempts to modify or delete a stored signature.

### Reports

| Method | Endpoint | Access |
|---|---|---|
| GET | /api/reports/requests | IT Officer |
| GET | /api/reports/devices | IT Officer |
| GET | /api/reports/faults | IT Officer |

## HTTP Status Codes

| Code | Description |
|---|---|
| 200 | Successful request |
| 201 | Resource created successfully |
| 400 | Invalid request data |
| 401 | Authentication required or invalid credentials |
| 403 | Access forbidden |
| 404 | Resource not found |
| 405 | Method not allowed |
| 409 | Conflict with the current resource state |
| 500 | Internal server or database error |

## Reports and Analytics

The application provides three reports:

1. Requests grouped by type and status.
2. Device balances by department.
3. Fault reports by department.

Reports are generated using SQL joins and aggregation functions.

## Security and Validation

- Password hashing.
- Session-based authentication.
- Role-based access control.
- Department-level access restrictions.
- Server-side and client-side validation.
- Parameterized SQL queries.
- Database transactions and row locking.
- Signature file validation and checksum verification.
- Environment variables for sensitive configuration.

## Testing

The application was tested using Postman, the browser, and a temporary concurrent approval test script.

Testing covered:

- Registration and login.
- Authentication and authorization.
- Device management.
- Stock receipt and balance calculation.
- Request creation, editing, and cancellation.
- Request approval, rejection, and completion.
- Separate request forms and input validation.
- Consistent JSON response formats.
- Signature validation and retrieval.
- Prevention of signature replacement and deletion.
- Concurrent request approval.
- Request date filtering.
- Low stock threshold and inventory filtering.
- Active and inactive device handling.
- Reports and analytics.
- Responsive design using browser mobile emulation.
- Python syntax verification.

## Screenshots

### Login Page

![Login Page](screenshots/01-login.png)

### Registration Page

![Registration Page](screenshots/02-registration.png)

### Department Dashboard

![Department Dashboard](screenshots/03-department-dashboard.png)

### IT Officer Dashboard

![IT Officer Dashboard](screenshots/04-it-dashboard.png)

### Store Inventory

![Store Inventory](screenshots/05-store-inventory.png)

### Request Details, History and Signature

![Request Details](screenshots/06-request-details.png)

### Reports and Analytics

![Reports Page](screenshots/07-reports.png)

## Version Control

The project follows a feature-branch workflow using Git and GitHub.

- main: Final project version.
- develop: Integration branch.
- feature branches: Individual project features.

GitHub Issues, commits, and pull requests are used to organize and track development.

## Author

Bandar Mislat Almuraykhi

Software Engineering Student

University of Hafar Al-Batin

Cooperative Training - Tuwaiq Academy