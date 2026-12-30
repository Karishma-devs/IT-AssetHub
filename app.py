import pandas as pd
import streamlit as st
import sqlite3
from database import initialize_database

st.set_page_config(
    page_title="IT AssetHub",
    page_icon="💻",
    layout="wide"
)

initialize_database()


def get_connection():
    return sqlite3.connect("it_assethub.db")


def get_deletion_eligibility(asset_count, access_count):
    has_assets = asset_count > 0
    has_access = access_count > 0

    if has_assets and has_access:
        return (
            False,
            "Cannot delete: Employee has linked IT assets "
            "and software access history."
        )
    if has_assets:
        return (
            False,
            "Cannot delete: Employee has linked IT assets."
        )
    if has_access:
        return (
            False,
            "Cannot delete: Employee has software access history."
        )
    return True, "Eligible for permanent deletion."


# =====================================
# DASHBOARD
# =====================================

conn = get_connection()
cursor = conn.cursor()

cursor.execute("SELECT COUNT(*) FROM employees")
employees = cursor.fetchone()[0]

cursor.execute("SELECT COUNT(*) FROM assets")
assets = cursor.fetchone()[0]

cursor.execute(
    "SELECT COUNT(*) FROM assets WHERE status = 'Allocated'"
)
allocated = cursor.fetchone()[0]

cursor.execute(
    "SELECT COUNT(*) FROM access_requests WHERE status = 'Pending'"
)
pending = cursor.fetchone()[0]

conn.close()

st.title("💻 IT AssetHub")
st.subheader("Enterprise IT Asset & Access Management System")

st.write(
    "Manage employees, IT assets, software access, "
    "and employee lifecycle activities in one place."
)

st.divider()

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Employees", employees)
col2.metric("Total IT Assets", assets)
col3.metric("Allocated Assets", allocated)
col4.metric("Pending Access Requests", pending)

st.divider()

st.header("Welcome to IT AssetHub")
st.success("Database connected successfully!")
st.caption("IT AssetHub | Python | Streamlit | SQLite")


# =====================================
# EMPLOYEE MANAGEMENT
# =====================================

st.divider()
st.header("👥 Employee Management")

st.subheader("Add New Employee")

with st.form("employee_form"):
    name = st.text_input("Employee Name")
    email = st.text_input("Work Email")

    department = st.selectbox(
        "Department",
        ["IT", "HR", "Finance", "Operations", "Sales"]
    )

    role = st.text_input("Job Role")

    submitted = st.form_submit_button("Add Employee")

    if submitted:
        if name.strip() and email.strip() and role.strip():
            conn = get_connection()

            try:
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO employees
                    (name, email, department, role)
                    VALUES (?, ?, ?, ?)
                """, (
                    name.strip(),
                    email.strip(),
                    department,
                    role.strip()
                ))

                cursor.execute("""
                    INSERT INTO audit_logs (action, details)
                    VALUES (?, ?)
                """, (
                    "Employee Added",
                    f"{name} ({email})"
                ))

                conn.commit()

                st.success(
                    f"Employee {name} added successfully!"
                )
                st.rerun()

            except sqlite3.IntegrityError:
                conn.rollback()
                st.error("This email address already exists.")

            finally:
                conn.close()

        else:
            st.warning("Please fill in all fields.")


# =====================================
# EMPLOYEE DIRECTORY WITH SEARCH
# AND FILTER
# =====================================

st.subheader("Employee Directory")

search_employee = st.text_input(
    "🔍 Search Employee",
    placeholder="Search by name or email..."
)

filter_department = st.selectbox(
    "Filter by Department",
    ["All", "IT", "HR", "Finance", "Operations", "Sales"]
)

filter_employee_status = st.selectbox(
    "Filter by Employee Status",
    ["All", "Active", "Inactive"]
)

conn = get_connection()

employee_data = conn.execute("""
    SELECT id, name, email, department, role, status
    FROM employees
""").fetchall()

conn.close()

if employee_data:
    employee_df = pd.DataFrame(
        employee_data,
        columns=[
            "ID", "Name", "Email",
            "Department", "Role", "Status"
        ]
    )

    if search_employee:
        employee_df = employee_df[
            employee_df["Name"].str.contains(
                search_employee, case=False, na=False
            )
            | employee_df["Email"].str.contains(
                search_employee, case=False, na=False
            )
        ]

    if filter_department != "All":
        employee_df = employee_df[
            employee_df["Department"] == filter_department
        ]

    if filter_employee_status != "All":
        employee_df = employee_df[
            employee_df["Status"] == filter_employee_status
        ]

    st.dataframe(
        employee_df,
        width="stretch",
        hide_index=True
    )

    if employee_df.empty:
        st.info("No matching employees found.")

else:
    st.info("No employees added yet.")


# =====================================
# DELETE EMPLOYEE
# =====================================

st.subheader("🗑️ Delete Employee")

st.write(
    "Permanently delete employees who have no linked IT assets "
    "or software access history. Employees with linked records "
    "are protected and must be offboarded instead."
)

if "delete_employee_feedback" in st.session_state:
    feedback_type, feedback_message = st.session_state.pop(
        "delete_employee_feedback"
    )
    if feedback_type == "success":
        st.success(feedback_message)
    else:
        st.error(feedback_message)

conn = get_connection()

try:
    employee_eligibility_rows = conn.execute("""
        SELECT
            e.id,
            e.name,
            e.email,
            e.department,
            e.role,
            e.status,
            COALESCE(a.asset_count, 0) AS asset_count,
            COALESCE(ar.access_count, 0) AS access_count
        FROM employees e
        LEFT JOIN (
            SELECT assigned_to, COUNT(*) AS asset_count
            FROM assets
            WHERE assigned_to IS NOT NULL
            GROUP BY assigned_to
        ) a ON a.assigned_to = e.id
        LEFT JOIN (
            SELECT employee_id, COUNT(*) AS access_count
            FROM access_requests
            WHERE employee_id IS NOT NULL
            GROUP BY employee_id
        ) ar ON ar.employee_id = e.id
        ORDER BY e.id ASC
    """).fetchall()
finally:
    conn.close()

if employee_eligibility_rows:
    eligibility_records = []
    deletable_employees = []

    for (
        emp_id, emp_name, emp_email, emp_dept,
        emp_role, emp_status, asset_count, access_count
    ) in employee_eligibility_rows:
        is_eligible, reason_text = get_deletion_eligibility(
            asset_count, access_count
        )

        record = {
            "Employee ID": emp_id,
            "Name": emp_name,
            "Email": emp_email,
            "Department": emp_dept,
            "Job Role": emp_role,
            "Status": emp_status,
            "Linked Assets": asset_count,
            "Access Requests": access_count,
            "Eligibility": "✅ Eligible" if is_eligible else "⛔ Blocked",
            "Reason": reason_text
        }
        eligibility_records.append(record)

        if is_eligible:
            deletable_employees.append(record)

    total_emp_count = len(eligibility_records)
    eligible_emp_count = len(deletable_employees)
    blocked_emp_count = total_emp_count - eligible_emp_count

    del_col1, del_col2, del_col3 = st.columns(3)
    del_col1.metric("Total Employees", total_emp_count)
    del_col2.metric("Eligible for Deletion", eligible_emp_count)
    del_col3.metric("Blocked from Deletion", blocked_emp_count)

    st.markdown("#### Employee Deletion Eligibility")

    eligibility_df = pd.DataFrame(eligibility_records)
    st.dataframe(
        eligibility_df,
        use_container_width=True,
        hide_index=True
    )

    with st.expander("Why is deletion blocked?"):
        st.markdown(
            "- **Linked IT assets:** Employees who currently have IT assets "
            "assigned to them cannot be permanently deleted.\n"
            "- **Software access history:** Employees with past or current "
            "software access requests (Pending, Approved, Rejected, or "
            "Revoked) cannot be permanently deleted.\n"
            "- **Preserving audit integrity:** Instead of permanently "
            "deleting blocked employees, use the **Employee Offboarding** "
            "section below to deactivate them, return assets, and revoke "
            "approved access while keeping history intact."
        )

    st.markdown("#### Permanent Deletion")

    if deletable_employees:
        delete_options = {
            f"{emp['Name']} (ID: {emp['Employee ID']}) - {emp['Email']}": emp
            for emp in deletable_employees
        }

        selected_delete_label = st.selectbox(
            "Select Eligible Employee to Delete",
            list(delete_options.keys()),
            key="selected_delete_employee_label"
        )

        selected_emp = delete_options[selected_delete_label]
        selected_emp_id = selected_emp["Employee ID"]

        with st.container(border=True):
            st.markdown("**Selected Employee Details**")
            info_col1, info_col2, info_col3 = st.columns(3)

            with info_col1:
                st.write(f"**Employee ID:** {selected_emp['Employee ID']}")
                st.write(f"**Name:** {selected_emp['Name']}")

            with info_col2:
                st.write(f"**Email:** {selected_emp['Email']}")
                st.write(f"**Department:** {selected_emp['Department']}")

            with info_col3:
                st.write(f"**Job Role:** {selected_emp['Job Role']}")
                st.write(f"**Status:** {selected_emp['Status']}")

        st.warning(
            "Permanent deletion cannot be undone. This action removes the "
            "employee record from IT AssetHub and records the event in "
            "System Audit Logs."
        )

        with st.form("delete_employee_form"):
            confirm_delete = st.checkbox(
                "I understand this action permanently deletes "
                f"{selected_emp['Name']} (ID: {selected_emp_id}) "
                "from the database.",
                key=f"confirm_delete_employee_{selected_emp_id}"
            )

            delete_submitted = st.form_submit_button("Delete Employee")

        if delete_submitted:
            if not confirm_delete:
                st.warning(
                    "Please check the confirmation box before deleting "
                    "the employee."
                )
            else:
                conn = get_connection()
                cursor = conn.cursor()
                deleted_successfully = False

                try:
                    cursor.execute("PRAGMA foreign_keys = ON")

                    cursor.execute("""
                        SELECT name, email, department, role, status
                        FROM employees
                        WHERE id = ?
                    """, (selected_emp_id,))

                    employee = cursor.fetchone()

                    if not employee:
                        st.error(
                            "Employee record not found. "
                            "It may have already been deleted."
                        )
                    else:
                        cursor.execute(
                            "SELECT COUNT(*) FROM assets "
                            "WHERE assigned_to = ?",
                            (selected_emp_id,)
                        )
                        live_asset_count = cursor.fetchone()[0]

                        cursor.execute(
                            "SELECT COUNT(*) FROM access_requests "
                            "WHERE employee_id = ?",
                            (selected_emp_id,)
                        )
                        live_access_count = cursor.fetchone()[0]

                        live_eligible, live_reason = get_deletion_eligibility(
                            live_asset_count, live_access_count
                        )

                        if not live_eligible:
                            conn.rollback()
                            st.error(live_reason)
                        else:
                            cursor.execute("""
                                DELETE FROM employees
                                WHERE id = ?
                                AND NOT EXISTS (
                                    SELECT 1
                                    FROM assets
                                    WHERE assigned_to = employees.id
                                )
                                AND NOT EXISTS (
                                    SELECT 1
                                    FROM access_requests
                                    WHERE employee_id = employees.id
                                )
                            """, (selected_emp_id,))

                            if cursor.rowcount == 1:
                                cursor.execute("""
                                    INSERT INTO audit_logs (action, details)
                                    VALUES (?, ?)
                                """, (
                                    "Employee Deleted",
                                    f"{employee[0]} ({employee[1]}) "
                                    f"| Employee ID: {selected_emp_id}"
                                ))

                                conn.commit()
                                deleted_successfully = True
                                st.session_state["delete_employee_feedback"] = (
                                    "success",
                                    f"Employee {employee[0]} "
                                    f"(ID: {selected_emp_id}) deleted "
                                    "successfully and recorded in Audit Logs."
                                )
                            else:
                                conn.rollback()
                                st.error(
                                    "Employee has linked records or is no "
                                    "longer available for deletion."
                                )

                except sqlite3.IntegrityError:
                    conn.rollback()
                    st.error(
                        "Cannot delete: Employee has linked records "
                        "enforced by database constraints."
                    )

                except sqlite3.Error as exc:
                    conn.rollback()
                    st.error(
                        "A database error occurred while deleting the "
                        f"employee: {exc}"
                    )

                finally:
                    conn.close()

                if deleted_successfully:
                    st.rerun()

    else:
        st.info(
            "No employees are currently eligible for permanent deletion. "
            "Review the Reason column in the table above to see why each "
            "employee is blocked. Use Employee Offboarding to deactivate "
            "employees with linked records."
        )

else:
    del_col1, del_col2, del_col3 = st.columns(3)
    del_col1.metric("Total Employees", 0)
    del_col2.metric("Eligible for Deletion", 0)
    del_col3.metric("Blocked from Deletion", 0)

    st.info("No employees found in the database yet.")


# =====================================
# IT ASSET MANAGEMENT
# =====================================

st.divider()
st.header("💻 IT Asset Management")

st.subheader("Register New IT Asset")

with st.form("asset_form"):
    asset_name = st.text_input("Asset Name")

    asset_type = st.selectbox(
        "Asset Type",
        [
            "Laptop", "Desktop", "Monitor",
            "Keyboard", "Mouse", "Printer", "Other"
        ]
    )

    serial_number = st.text_input("Serial Number")

    asset_status = st.selectbox(
        "Asset Status",
        ["Available", "Under Maintenance"]
    )

    asset_submitted = st.form_submit_button("Register Asset")

    if asset_submitted:
        if asset_name.strip() and serial_number.strip():
            conn = get_connection()

            try:
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO assets
                    (asset_name, asset_type, serial_number, status)
                    VALUES (?, ?, ?, ?)
                """, (
                    asset_name.strip(),
                    asset_type,
                    serial_number.strip(),
                    asset_status
                ))

                cursor.execute("""
                    INSERT INTO audit_logs (action, details)
                    VALUES (?, ?)
                """, (
                    "Asset Registered",
                    f"{asset_name} - {serial_number}"
                ))

                conn.commit()

                st.success("IT Asset registered successfully!")
                st.rerun()

            except sqlite3.IntegrityError:
                conn.rollback()
                st.error("This serial number already exists.")

            finally:
                conn.close()

        else:
            st.warning(
                "Please enter the asset name and serial number."
            )


# =====================================
# ASSET INVENTORY WITH SEARCH
# AND FILTER
# =====================================

st.subheader("IT Asset Inventory")

search_asset = st.text_input(
    "🔍 Search Asset",
    placeholder="Search by asset name or serial number..."
)

filter_status = st.selectbox(
    "Filter by Asset Status",
    ["All", "Available", "Allocated", "Under Maintenance"]
)

conn = get_connection()

asset_data = conn.execute("""
    SELECT id, asset_name, asset_type, serial_number, status
    FROM assets
""").fetchall()

conn.close()

if asset_data:
    asset_df = pd.DataFrame(
        asset_data,
        columns=[
            "ID", "Asset Name", "Type",
            "Serial Number", "Status"
        ]
    )

    if search_asset:
        asset_df = asset_df[
            asset_df["Asset Name"].str.contains(
                search_asset, case=False, na=False
            )
            | asset_df["Serial Number"].str.contains(
                search_asset, case=False, na=False
            )
        ]

    if filter_status != "All":
        asset_df = asset_df[
            asset_df["Status"] == filter_status
        ]

    st.dataframe(
        asset_df,
        use_container_width=True,
        hide_index=True
    )

    if asset_df.empty:
        st.info("No matching assets found.")

else:
    st.info("No IT assets registered yet.")


# =====================================
# ASSET ALLOCATION
# =====================================

st.divider()
st.header("🔄 Asset Allocation")

conn = get_connection()

employees_list = conn.execute("""
    SELECT id, name
    FROM employees
    WHERE status = 'Active'
""").fetchall()

available_assets = conn.execute("""
    SELECT id, asset_name, serial_number
    FROM assets
    WHERE status = 'Available'
""").fetchall()

conn.close()

if employees_list and available_assets:

    employee_options = {
        f"{name} (ID: {emp_id})": emp_id
        for emp_id, name in employees_list
    }

    asset_options = {
        f"{name} - {serial}": asset_id
        for asset_id, name, serial in available_assets
    }

    with st.form("allocation_form"):

        selected_employee = st.selectbox(
            "Select Employee",
            list(employee_options.keys())
        )

        selected_asset = st.selectbox(
            "Select Available Asset",
            list(asset_options.keys())
        )

        allocate = st.form_submit_button("Allocate Asset")

        if allocate:
            conn = get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE assets
                SET status = 'Allocated', assigned_to = ?
                WHERE id = ? AND status = 'Available'
            """, (
                employee_options[selected_employee],
                asset_options[selected_asset]
            ))

            if cursor.rowcount == 1:

                cursor.execute("""
                    INSERT INTO audit_logs (action, details)
                    VALUES (?, ?)
                """, (
                    "Asset Allocated",
                    f"{selected_asset} assigned to {selected_employee}"
                ))

                conn.commit()
                st.success("Asset allocated successfully!")

            else:
                st.warning("This asset is no longer available.")

            conn.close()
            st.rerun()

else:
    st.info(
        "Add an active employee and an available asset before allocation."
    )


st.subheader("Current Asset Allocations")

conn = get_connection()

allocation_data = conn.execute("""
    SELECT assets.id, assets.asset_name,
           assets.serial_number, employees.name
    FROM assets
    JOIN employees ON assets.assigned_to = employees.id
    WHERE assets.status = 'Allocated'
""").fetchall()

conn.close()

if allocation_data:
    allocation_df = pd.DataFrame(
        allocation_data,
        columns=[
            "Asset ID", "Asset",
            "Serial Number", "Assigned Employee"
        ]
    )

    st.dataframe(
        allocation_df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No assets allocated yet.")


# =====================================
# SOFTWARE ACCESS MANAGEMENT
# =====================================

st.divider()
st.header("🔐 Software Access Management")

st.subheader("Submit Software Access Request")

conn = get_connection()

active_employees = conn.execute("""
    SELECT id, name
    FROM employees
    WHERE status = 'Active'
""").fetchall()

conn.close()

if active_employees:

    employee_options = {
        f"{name} (ID: {emp_id})": emp_id
        for emp_id, name in active_employees
    }

    with st.form("access_request_form"):

        selected_employee = st.selectbox(
            "Employee",
            list(employee_options.keys())
        )

        software = st.selectbox(
            "Select Software",
            [
                "Microsoft 365",
                "Jira",
                "Salesforce",
                "Power BI",
                "Slack",
                "GitHub"
            ]
        )

        reason = st.text_area("Reason for Access")

        request_submitted = st.form_submit_button(
            "Submit Access Request"
        )

        if request_submitted:

            if reason.strip():
                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO access_requests
                    (employee_id, software_name, status, reason)
                    VALUES (?, ?, 'Pending', ?)
                """, (
                    employee_options[selected_employee],
                    software,
                    reason.strip()
                ))

                cursor.execute("""
                    INSERT INTO audit_logs (action, details)
                    VALUES (?, ?)
                """, (
                    "Access Requested",
                    f"{selected_employee} requested {software}"
                ))

                conn.commit()
                conn.close()

                st.success(
                    "Access request submitted successfully!"
                )
                st.rerun()

            else:
                st.warning("Please provide a reason for access.")

else:
    st.info(
        "Add an active employee before submitting a request."
    )


st.subheader("Software Access Requests")

conn = get_connection()

requests_data = conn.execute("""
    SELECT access_requests.id,
           employees.name,
           access_requests.software_name,
           access_requests.reason,
           access_requests.status
    FROM access_requests
    JOIN employees
    ON access_requests.employee_id = employees.id
""").fetchall()

conn.close()

if requests_data:
    requests_df = pd.DataFrame(
        requests_data,
        columns=[
            "Request ID", "Employee",
            "Software", "Reason", "Status"
        ]
    )

    st.dataframe(
        requests_df,
        use_container_width=True,
        hide_index=True
    )

else:
    st.info("No software access requests yet.")


# =====================================
# ADMIN APPROVAL CENTER
# =====================================

st.divider()
st.header("🛡️ Admin Approval Center")

st.subheader("Review Pending Access Requests")

conn = get_connection()

pending_requests = conn.execute("""
    SELECT access_requests.id,
           employees.name,
           access_requests.software_name,
           access_requests.reason
    FROM access_requests
    JOIN employees
    ON access_requests.employee_id = employees.id
    WHERE access_requests.status = 'Pending'
""").fetchall()

conn.close()

if pending_requests:

    for request_id, employee_name, software_name, reason in pending_requests:

        with st.container(border=True):

            st.write(f"**Request ID:** {request_id}")
            st.write(f"**Employee:** {employee_name}")
            st.write(f"**Software:** {software_name}")
            st.write(f"**Reason:** {reason or 'Not provided'}")

            col1, col2 = st.columns(2)

            with col1:
                if st.button(
                    "Approve",
                    key=f"approve_{request_id}"
                ):

                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        UPDATE access_requests
                        SET status = 'Approved'
                        WHERE id = ? AND status = 'Pending'
                    """, (request_id,))

                    if cursor.rowcount == 1:
                        cursor.execute("""
                            INSERT INTO audit_logs (action, details)
                            VALUES (?, ?)
                        """, (
                            "Access Approved",
                            f"{employee_name} - {software_name}"
                        ))

                    conn.commit()
                    conn.close()

                    st.success("Access request approved!")
                    st.rerun()

            with col2:
                if st.button(
                    "Reject",
                    key=f"reject_{request_id}"
                ):

                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        UPDATE access_requests
                        SET status = 'Rejected'
                        WHERE id = ? AND status = 'Pending'
                    """, (request_id,))

                    if cursor.rowcount == 1:
                        cursor.execute("""
                            INSERT INTO audit_logs (action, details)
                            VALUES (?, ?)
                        """, (
                            "Access Rejected",
                            f"{employee_name} - {software_name}"
                        ))

                    conn.commit()
                    conn.close()

                    st.warning("Access request rejected!")
                    st.rerun()

else:
    st.success(
        "No pending access requests. All requests reviewed!"
    )


# =====================================
# SYSTEM AUDIT LOGS
# =====================================

st.divider()
st.header("📋 System Audit Logs")

st.write(
    "Track important activities performed in IT AssetHub."
)

conn = get_connection()

logs = conn.execute("""
    SELECT id, action, details, created_at
    FROM audit_logs
    ORDER BY id DESC
""").fetchall()

conn.close()

if logs:

    logs_df = pd.DataFrame(
        logs,
        columns=[
            "Log ID", "Action",
            "Details", "Date & Time"
        ]
    )

    st.dataframe(
        logs_df,
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        label="Download Audit Logs (CSV)",
        data=logs_df.to_csv(index=False).encode("utf-8"),
        file_name="it_assethub_audit_logs.csv",
        mime="text/csv"
    )

else:
    st.info("No audit logs available yet.")


# =====================================
# EMPLOYEE OFFBOARDING
# =====================================

st.divider()
st.header("🚪 Employee Offboarding")

st.write(
    "Process employee exits, return allocated IT assets, "
    "and revoke approved software access."
)

conn = get_connection()

active_employees = conn.execute("""
    SELECT id, name, department, role
    FROM employees
    WHERE status = 'Active'
""").fetchall()

conn.close()

if active_employees:

    employee_options = {
        f"{name} (ID: {emp_id}) - {department}": emp_id
        for emp_id, name, department, role in active_employees
    }

    with st.form("offboarding_form"):

        selected_employee = st.selectbox(
            "Select Employee to Offboard",
            list(employee_options.keys())
        )

        exit_reason = st.selectbox(
            "Reason for Leaving",
            [
                "Resignation",
                "Contract Completed",
                "Termination",
                "Retirement",
                "Other"
            ]
        )

        confirm_offboarding = st.checkbox(
            "I confirm that this employee should be offboarded."
        )

        submit_offboarding = st.form_submit_button(
            "Process Employee Offboarding"
        )

        if submit_offboarding:

            if confirm_offboarding:

                employee_id = employee_options[selected_employee]

                conn = get_connection()
                cursor = conn.cursor()

                cursor.execute("""
                    UPDATE employees
                    SET status = 'Inactive'
                    WHERE id = ? AND status = 'Active'
                """, (employee_id,))

                cursor.execute("""
                    UPDATE assets
                    SET status = 'Available',
                        assigned_to = NULL
                    WHERE assigned_to = ?
                """, (employee_id,))

                cursor.execute("""
                    UPDATE access_requests
                    SET status = 'Revoked'
                    WHERE employee_id = ?
                    AND status = 'Approved'
                """, (employee_id,))

                cursor.execute("""
                    INSERT INTO audit_logs (action, details)
                    VALUES (?, ?)
                """, (
                    "Employee Offboarded",
                    f"{selected_employee} | Reason: {exit_reason}"
                ))

                conn.commit()
                conn.close()

                st.success(
                    f"{selected_employee} successfully offboarded!"
                )

                st.rerun()

            else:
                st.warning(
                    "Please confirm the employee offboarding."
                )

else:
    st.info(
        "There are no active employees available for offboarding."
    )


# =====================================
# EMPLOYEE REACTIVATION
# =====================================

st.divider()
st.header("♻️ Employee Reactivation")

conn = get_connection()

inactive_employees = conn.execute("""
    SELECT id, name, department
    FROM employees
    WHERE status = 'Inactive'
""").fetchall()

conn.close()

if inactive_employees:

    employee_options = {
        f"{name} (ID: {emp_id}) - {department}": emp_id
        for emp_id, name, department in inactive_employees
    }

    selected_employee = st.selectbox(
        "Select Employee to Reactivate",
        list(employee_options.keys())
    )

    if st.button("Reactivate Employee"):

        employee_id = employee_options[selected_employee]

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE employees
            SET status = 'Active'
            WHERE id = ? AND status = 'Inactive'
        """, (employee_id,))

        if cursor.rowcount == 1:
            cursor.execute("""
                INSERT INTO audit_logs (action, details)
                VALUES (?, ?)
            """, (
                "Employee Reactivated",
                selected_employee
            ))

            conn.commit()
            st.success("Employee reactivated successfully!")

        else:
            st.warning("Employee status has already changed.")

        conn.close()
        st.rerun()

else:
    st.info(
        "No inactive employees available for reactivation."
    )
