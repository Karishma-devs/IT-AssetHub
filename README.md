
# IT AssetHub – IT Asset & Employee Lifecycle Management System

IT AssetHub is a Python-based web application built to simulate IT operations workflows, including employee management, IT asset tracking, software access requests, approval management, and employee lifecycle operations.

## Features

- **Dashboard:** View employee, IT asset, allocation, and pending request statistics.
- **Employee Management:** Add, view, search, and filter employee records.
- **IT Asset Management:** Register IT assets and manage inventory.
- **Asset Allocation:** Assign available IT assets to active employees.
- **Software Access Management:** Submit software access requests with reasons.
- **Admin Approval Center:** Approve or reject software access requests.
- **Employee Offboarding:** Deactivate employees, release allocated assets, and revoke approved software access.
- **Employee Reactivation:** Reactivate previously inactive employee records.
- **Audit Logs:** Track system activities and download audit records as CSV.

## Technologies Used

- Python
- Streamlit
- SQLite
- Pandas
- Plotly

## Project Structure

```text
IT-AssetHub/
│
├── app.py
├── database.py
├── requirements.txt
├── README.md
├── .gitignore
└── it_assethub.db
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd IT-AssetHub
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

### 3. Activate the Environment (Windows)

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run the Application

```bash
streamlit run app.py
```

## Key Learning Outcomes

- Python application development
- Database management using SQLite
- CRUD operations
- IT asset lifecycle management
- Employee lifecycle management
- Software access approval workflows
- Data search and filtering
- Audit logging and CSV reporting

## Disclaimer

This project is an educational simulation of IT operations workflows. It does not connect to real enterprise identity management or asset provisioning systems.
