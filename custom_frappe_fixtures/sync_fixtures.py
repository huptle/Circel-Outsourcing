#!/usr/bin/env python3
"""
Sync Custom Frappe Fixtures to Local or Remote Frappe Site
Usage:
  python3 sync_fixtures.py [site-name]
"""

import os
import sys
import json
import shutil

def get_fixtures_dir():
    return os.path.dirname(os.path.abspath(__file__))

def sync_client_scripts():
    import frappe
    cs_dir = os.path.join(get_fixtures_dir(), "client_scripts")
    if not os.path.exists(cs_dir):
        return

    print("--> Syncing Client Scripts...")
    for filename in os.listdir(cs_dir):
        if not filename.endswith(".js"):
            continue
        filepath = os.path.join(cs_dir, filename)
        with open(filepath, "r", encoding="utf-8") as f:
            code = f.read()

        script_name = filename[:-3].replace("___", " - ")
        view = "List" if "List" in filename else "Form"

        # Determine doctype accurately from script content or mapping
        import re
        m = re.search(r"frappe\.ui\.form\.on\(['\"]([^'\"]+)['\"]", code) or re.search(r"frappe\.listview_settings\['([^']+)'\]", code)
        if m:
            doctype = m.group(1)
        elif "Salary_Slip" in filename:
            doctype = "Salary Slip"
        elif "Salary_Structure_Assignment" in filename or "SSA" in filename:
            doctype = "Salary Structure Assignment"
        elif "Job_Offer" in filename:
            doctype = "Job Offer"
        elif "Employee" in filename:
            doctype = "Employee"
        elif "Attendance" in filename:
            doctype = "Attendance"
        else:
            doctype = script_name.split(" - ")[0].replace("_", " ")

        existing = frappe.db.get_value("Client Script", {"name": script_name}) or frappe.db.get_value("Client Script", {"dt": doctype, "view": view})
        if existing:
            doc = frappe.get_doc("Client Script", existing)
            doc.script = code
            doc.enabled = 1
            doc.save(ignore_permissions=True)
            print(f"  ✓ Updated Client Script: {existing}")
        else:
            doc = frappe.get_doc({
                "doctype": "Client Script",
                "name": script_name,
                "dt": doctype,
                "view": view,
                "script": code,
                "enabled": 1
            })
            doc.insert(ignore_permissions=True)
            print(f"  ✓ Created Client Script: {script_name}")
    frappe.db.commit()

def sync_print_formats():
    import frappe
    pf_dir = os.path.join(get_fixtures_dir(), "print_formats")
    if not os.path.exists(pf_dir):
        return

    print("--> Syncing Print Formats...")
    # 1. HTML Formats
    for filename in os.listdir(pf_dir):
        if filename.endswith(".html"):
            filepath = os.path.join(pf_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                html = f.read()

            pf_name = filename[:-5].replace("_", " ")
            doc_type = "Job Offer"
            if "Appointment Letter - Employee" in pf_name:
                doc_type = "Employee"
            elif "Appointment" in pf_name:
                doc_type = "Job Offer"
            elif "Experience" in pf_name or "Relieving" in pf_name or "1099" in pf_name:
                doc_type = "Employee"
            elif "Salary" in pf_name:
                doc_type = "Salary Structure Assignment"

            if frappe.db.exists("Print Format", pf_name):
                doc = frappe.get_doc("Print Format", pf_name)
                doc.html = html
                doc.doc_type = doc_type
                doc.custom_format = 1
                doc.print_format_type = "Jinja"
                doc.save(ignore_permissions=True)
                print(f"  ✓ Updated Print Format: {pf_name}")
            else:
                doc = frappe.get_doc({
                    "doctype": "Print Format",
                    "name": pf_name,
                    "standard": "No",
                    "custom_format": 1,
                    "print_format_type": "Jinja",
                    "doc_type": doc_type,
                    "html": html
                })
                doc.insert(ignore_permissions=True)
                print(f"  ✓ Created Print Format: {pf_name}")

        # 2. JSON Formats (e.g. Salary Slip Standard / Timesheet)
        elif filename.endswith(".json"):
            filepath = os.path.join(pf_dir, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                pf_dict = json.load(f)

            pf_name = pf_dict.get("name")
            if not pf_name:
                continue

            if frappe.db.exists("Print Format", pf_name):
                update_fields = {}
                for k in ["format_data", "css", "disabled", "custom_format", "print_format_builder", "print_format_type"]:
                    if k in pf_dict:
                        update_fields[k] = pf_dict[k]
                frappe.db.set_value("Print Format", pf_name, update_fields)
                print(f"  ✓ Updated JSON Print Format: {pf_name}")
            else:
                doc = frappe.get_doc(pf_dict)
                doc.flags.in_import = True
                doc.insert(ignore_permissions=True)
                print(f"  ✓ Inserted JSON Print Format: {pf_name}")

    # Disable Salary Slip with Year to Date
    if frappe.db.exists("Print Format", "Salary Slip with Year to Date"):
        frappe.db.set_value("Print Format", "Salary Slip with Year to Date", "disabled", 1)

    frappe.db.commit()

def sync_company_logos():
    import frappe
    fixtures_logo_dir = os.path.join(get_fixtures_dir(), "logos")
    public_files_dir = frappe.get_site_path("public", "files")
    
    circle_logo_src = os.path.join(fixtures_logo_dir, "circle_outsourcing_logo.png")
    gcs_logo_src = os.path.join(fixtures_logo_dir, "gcs_logo.png")
    
    if os.path.exists(circle_logo_src) and os.path.exists(public_files_dir):
        dest = os.path.join(public_files_dir, "circle_outsourcing_logo.png")
        shutil.copy2(circle_logo_src, dest)
        if frappe.db.exists("Company", "Circle Outsourcing"):
            frappe.db.set_value("Company", "Circle Outsourcing", "company_logo", "/files/circle_outsourcing_logo.png")
            print("  ✓ Linked Circle Outsourcing logo")
            
    if os.path.exists(gcs_logo_src) and os.path.exists(public_files_dir):
        dest = os.path.join(public_files_dir, "gcs_logo.png")
        shutil.copy2(gcs_logo_src, dest)
        if frappe.db.exists("Company", "Global Complete Solutions"):
            frappe.db.set_value("Company", "Global Complete Solutions", "company_logo", "/files/gcs_logo.png")
            print("  ✓ Linked Global Complete Solutions logo")
    frappe.db.commit()

def sync_employee_custom_fields():
    import frappe
    fields = [
        {"fieldname": "custom_aadhaar_number", "label": "Aadhaar Number", "fieldtype": "Data", "insert_after": "personal_email"},
        {"fieldname": "custom_fathers_name", "label": "Father's Name", "fieldtype": "Data", "insert_after": "custom_aadhaar_number"},
        {"fieldname": "custom_spouse_name", "label": "Spouse Name", "fieldtype": "Data", "insert_after": "custom_fathers_name"},
        {"fieldname": "custom_referred_by", "label": "Referred By", "fieldtype": "Data", "insert_after": "custom_spouse_name"},
        {"fieldname": "custom_probation_period_days", "label": "Probation Period (Days)", "fieldtype": "Int", "insert_after": "custom_referred_by"},
        {"fieldname": "custom_allow_self_onboarding", "label": "Allow employee to fill in their information", "fieldtype": "Check", "insert_after": "custom_probation_period_days"},
        # 8 missing columns from Master data Cirlce and GCS.xlsx (A–BJ, 62/62 coverage)
        {"fieldname": "custom_last_working_date", "label": "Last Working Date", "fieldtype": "Date", "insert_after": "relieving_date"},
        {"fieldname": "custom_anniversary_date", "label": "Anniversary Date", "fieldtype": "Date", "insert_after": "marital_status"},
        {"fieldname": "custom_notice_period_probation", "label": "Notice Period In Probation (Days)", "fieldtype": "Int", "insert_after": "notice_number_of_days"},
        {"fieldname": "custom_onboarding_status", "label": "Onboarding Status", "fieldtype": "Select", "options": "\nPending\nIn Progress\nCompleted\nApproved", "insert_after": "status"},
        {"fieldname": "custom_esi_employee_contrib", "label": "Retirals ESI Employee Contribution", "fieldtype": "Currency", "insert_after": "custom_esi_employer_contrib"},
        {"fieldname": "custom_pf_employee_contrib", "label": "Retirals PF Employee Contribution", "fieldtype": "Currency", "insert_after": "custom_pf_employer_contrib"},
        {"fieldname": "custom_lwf_employee_contrib", "label": "Retirals LWF Employee Contribution", "fieldtype": "Currency", "insert_after": "custom_esi_employee_contrib"},
        {"fieldname": "custom_lwf_employer_contrib", "label": "Retirals LWF Employer Contribution", "fieldtype": "Currency", "insert_after": "custom_lwf_employee_contrib"},
        # greytHR Phase: Stop Salary (absconding) & Group Insurance sub-tab
        {"fieldname": "custom_stop_salary", "label": "Stop Salary (Hold / Absconding)", "fieldtype": "Check", "insert_after": "status"},
        {"fieldname": "custom_insurance_type", "label": "Insurance Type", "fieldtype": "Select", "options": "\nGroup Mediclaim\nGroup Personal Accident\nTerm Life\nESIC Only\nOther", "insert_after": "health_insurance_no"},
        {"fieldname": "custom_insurance_provider", "label": "Insurance Provider Name", "fieldtype": "Data", "insert_after": "custom_insurance_type"},
        {"fieldname": "custom_policy_number", "label": "Insurance Policy Number", "fieldtype": "Data", "insert_after": "custom_insurance_provider"},
        {"fieldname": "custom_insurance_nominee", "label": "Insurance Nominee & Relation", "fieldtype": "Data", "insert_after": "custom_policy_number"},
        {"fieldname": "custom_insurance_sum_insured", "label": "Sum Insured (INR)", "fieldtype": "Currency", "insert_after": "custom_insurance_nominee"},
        # Call recording (new.wav): Mandatory Yes/No insurance flags + optional policy details
        {"fieldname": "custom_accidental_insurance", "label": "Accidental Insurance", "fieldtype": "Select", "options": "No\nYes", "default": "No", "insert_after": "custom_insurance_sum_insured"},
        {"fieldname": "custom_group_mediclaim", "label": "Group Mediclaim Insurance", "fieldtype": "Select", "options": "No\nYes", "default": "No", "insert_after": "custom_accidental_insurance"},
        {"fieldname": "custom_workmen_compensation", "label": "Workmen Compensation", "fieldtype": "Select", "options": "No\nYes", "default": "No", "insert_after": "custom_group_mediclaim"},
        {"fieldname": "custom_insurance_valid_till", "label": "Insurance Valid Till Date", "fieldtype": "Date", "insert_after": "custom_workmen_compensation"},
        {"fieldname": "custom_insurance_covered", "label": "Who is Covered (Self/Family/Kids)", "fieldtype": "Data", "insert_after": "custom_insurance_valid_till"},
    ]
    for f in fields:
        name = f"Employee-{f['fieldname']}"
        if not frappe.db.exists("Custom Field", name):
            doc = frappe.get_doc({
                "doctype": "Custom Field",
                "dt": "Employee",
                "fieldname": f["fieldname"],
                "label": f["label"],
                "fieldtype": f["fieldtype"],
                "options": f.get("options"),
                "insert_after": f["insert_after"],
            })
            doc.insert(ignore_permissions=True)
            print(f"  + Created Custom Field: {name}")
    frappe.db.commit()

def sync_job_offer_custom_fields():
    import frappe
    fields = [
        {"fieldname": "custom_candidate_address", "label": "Candidate Address", "fieldtype": "Small Text", "insert_after": "applicant_email"},
        {"fieldname": "custom_offer_template", "label": "Offer Letter Template", "fieldtype": "Select", "options": "Non-IT\nIT", "default": "Non-IT", "insert_after": "custom_candidate_address"},
        {"fieldname": "custom_employee_code", "label": "Employee Code", "fieldtype": "Data", "insert_after": "custom_offer_template"},
        {"fieldname": "custom_client_address", "label": "Client Address / Location", "fieldtype": "Small Text", "insert_after": "custom_client_name"},
        {"fieldname": "custom_actual_joining_date", "label": "Actual Joining / Appointment Date", "fieldtype": "Date", "insert_after": "offer_date"},
        {"fieldname": "custom_onboarding_date", "label": "Onboarding Completed Date", "fieldtype": "Date", "insert_after": "custom_actual_joining_date"},
        {"fieldname": "custom_pt_employee", "label": "Professional Tax (PT - Employee)", "fieldtype": "Currency", "default": "0", "insert_after": "custom_esi_employee"},
        {"fieldname": "custom_lwf_employee", "label": "LWF (Employee)", "fieldtype": "Currency", "default": "0", "insert_after": "custom_pt_employee"},
        {"fieldname": "custom_lwf_employer", "label": "LWF (Employer)", "fieldtype": "Currency", "default": "0", "insert_after": "custom_lwf_employee"},
    ]
    for f in fields:
        name = f"Job Offer-{f['fieldname']}"
        if not frappe.db.exists("Custom Field", name):
            doc = frappe.get_doc({
                "doctype": "Custom Field",
                "dt": "Job Offer",
                "fieldname": f["fieldname"],
                "label": f["label"],
                "fieldtype": f["fieldtype"],
                "options": f.get("options"),
                "default": f.get("default"),
                "insert_after": f["insert_after"],
            })
            doc.insert(ignore_permissions=True)
            print(f"  + Created Custom Field: {name}")
    frappe.db.commit()

def sync_company_custom_fields():
    import frappe
    fields = [
        {"fieldname": "custom_gst_number", "label": "GST Number (GSTIN)", "fieldtype": "Data", "insert_after": "tax_id"},
        {"fieldname": "custom_pan_number", "label": "PAN Number", "fieldtype": "Data", "insert_after": "custom_gst_number"},
        {"fieldname": "custom_cin_number", "label": "CIN Number", "fieldtype": "Data", "insert_after": "custom_pan_number"},
        {"fieldname": "custom_registered_address", "label": "Registered Address", "fieldtype": "Small Text", "insert_after": "website"},
    ]
    for f in fields:
        name = f"Company-{f['fieldname']}"
        if not frappe.db.exists("Custom Field", name):
            doc = frappe.get_doc({
                "doctype": "Custom Field",
                "dt": "Company",
                "fieldname": f["fieldname"],
                "label": f["label"],
                "fieldtype": f["fieldtype"],
                "insert_after": f["insert_after"],
            })
            doc.insert(ignore_permissions=True)
            print(f"  + Created Custom Field: {name}")
    frappe.db.commit()

def sync_onboarding_submission_doctype():
    import frappe
    dt_name = "Employee Onboarding Submission"
    if frappe.db.exists("DocType", dt_name):
        return
    doc = frappe.get_doc({
        "doctype": "DocType",
        "name": dt_name,
        "module": "HR",
        "custom": 1,
        "autoname": "format:ONB-{YYYY}-{#####}",
        "title_field": "first_name",
        "track_changes": 1,
        "fields": [
            {"fieldname": "employee", "label": "Employee", "fieldtype": "Link", "options": "Employee"},
            {"fieldname": "employee_email", "label": "Employee Email", "fieldtype": "Data", "reqd": 1, "in_list_view": 1},
            {"fieldname": "company", "label": "Company", "fieldtype": "Link", "options": "Company", "in_list_view": 1},
            {"fieldname": "status", "label": "Status", "fieldtype": "Select", "options": "Draft\nSubmitted\nApproved\nRejected", "default": "Draft", "in_list_view": 1},
            {"fieldname": "sec_personal", "label": "Personal & Photo", "fieldtype": "Section Break"},
            {"fieldname": "first_name", "label": "First Name", "fieldtype": "Data", "reqd": 1, "in_list_view": 1},
            {"fieldname": "middle_name", "label": "Middle Name", "fieldtype": "Data"},
            {"fieldname": "last_name", "label": "Last Name", "fieldtype": "Data"},
            {"fieldname": "date_of_birth", "label": "Date of Birth", "fieldtype": "Date"},
            {"fieldname": "gender", "label": "Gender", "fieldtype": "Select", "options": "\nMale\nFemale\nOther\nPrefer not to say"},
            {"fieldname": "mobile_no", "label": "Mobile Number", "fieldtype": "Data"},
            {"fieldname": "blood_group", "label": "Blood Group", "fieldtype": "Select", "options": "\nA+\nA-\nB+\nB-\nAB+\nAB-\nO+\nO-"},
            {"fieldname": "marital_status", "label": "Marital Status", "fieldtype": "Select", "options": "\nSingle\nMarried\nDivorced\nWidowed"},
            {"fieldname": "profile_photo", "label": "Profile Photo", "fieldtype": "Attach Image"},
            {"fieldname": "sec_family", "label": "Family & Emergency", "fieldtype": "Section Break"},
            {"fieldname": "fathers_name", "label": "Father's Name", "fieldtype": "Data"},
            {"fieldname": "spouse_name", "label": "Spouse Name", "fieldtype": "Data"},
            {"fieldname": "emergency_contact_name", "label": "Emergency Contact Name", "fieldtype": "Data"},
            {"fieldname": "emergency_contact_number", "label": "Emergency Contact Number", "fieldtype": "Data"},
            {"fieldname": "current_address", "label": "Current Address", "fieldtype": "Small Text"},
            {"fieldname": "permanent_address", "label": "Permanent Address", "fieldtype": "Small Text"},
            {"fieldname": "address_proof", "label": "Address Proof", "fieldtype": "Attach"},
            {"fieldname": "sec_kyc", "label": "KYC & Bank Details", "fieldtype": "Section Break"},
            {"fieldname": "aadhaar_number", "label": "Aadhaar Number", "fieldtype": "Data"},
            {"fieldname": "aadhaar_doc", "label": "Aadhaar Document", "fieldtype": "Attach"},
            {"fieldname": "pan_number", "label": "PAN Number", "fieldtype": "Data"},
            {"fieldname": "pan_doc", "label": "PAN Document", "fieldtype": "Attach"},
            {"fieldname": "uan_number", "label": "UAN Number", "fieldtype": "Data"},
            {"fieldname": "esic_number", "label": "ESIC Number", "fieldtype": "Data"},
            {"fieldname": "bank_name", "label": "Bank Name", "fieldtype": "Data"},
            {"fieldname": "bank_ac_no", "label": "Bank Account Number", "fieldtype": "Data"},
            {"fieldname": "ifsc_code", "label": "IFSC Code", "fieldtype": "Data"},
            {"fieldname": "bank_proof", "label": "Cancelled Cheque / Passbook", "fieldtype": "Attach"},
            {"fieldname": "sec_edu", "label": "Qualification & Experience", "fieldtype": "Section Break"},
            {"fieldname": "highest_qualification", "label": "Highest Qualification", "fieldtype": "Data"},
            {"fieldname": "qualification_doc", "label": "Qualification Certificate", "fieldtype": "Attach"},
            {"fieldname": "previous_employer", "label": "Previous Employer", "fieldtype": "Data"},
            {"fieldname": "total_experience", "label": "Total Experience (Years)", "fieldtype": "Data"},
            {"fieldname": "sec_review", "label": "HR Verification", "fieldtype": "Section Break"},
            {"fieldname": "reviewer_remarks", "label": "Reviewer Remarks", "fieldtype": "Small Text"},
            {"fieldname": "submitted_on", "label": "Submitted On", "fieldtype": "Datetime"},
            {"fieldname": "reviewed_by", "label": "Reviewed By", "fieldtype": "Data"},
            {"fieldname": "reviewed_on", "label": "Reviewed On", "fieldtype": "Datetime"},
        ],
        "permissions": [
            {"role": "System Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "export": 1},
            {"role": "HR Manager", "read": 1, "write": 1, "create": 1, "delete": 1, "export": 1},
            {"role": "HR User", "read": 1, "write": 1, "create": 1, "export": 1},
            {"role": "Employee", "read": 1, "write": 1, "create": 1},
        ],
    })
    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    print(f"  + Created DocType: {dt_name}")

def sync_employee_portal_access():
    import frappe
    if not frappe.db.exists("Role", "Employee"):
        return

    # 1. Ensure Employee role has read/create/write permissions needed for Self-Service Portal
    portal_perms = [
        ("Employee", 1, 0, 0, 0),
        ("Employee Onboarding Submission", 1, 1, 1, 1),
        ("Leave Application", 1, 1, 1, 0),
        ("Salary Slip", 1, 0, 0, 0),
        ("Salary Structure Assignment", 1, 0, 0, 0),
        ("Holiday List", 1, 0, 0, 0),
        ("Note", 1, 0, 0, 0),
        ("Employee Separation", 1, 1, 1, 0),
        ("Employee Grievance", 1, 1, 1, 0),
    ]
    for dt, r, w, c, if_own in portal_perms:
        if not frappe.db.exists("DocType", dt):
            continue
        existing = frappe.db.exists("Custom DocPerm", {"parent": dt, "role": "Employee", "permlevel": 0})
        if existing:
            frappe.db.set_value("Custom DocPerm", existing, {"read": r, "write": w, "create": c, "if_owner": if_own})
        else:
            perm = frappe.get_doc({
                "doctype": "Custom DocPerm",
                "parent": dt,
                "parenttype": "DocType",
                "parentfield": "permissions",
                "role": "Employee",
                "permlevel": 0,
                "read": r,
                "write": w,
                "create": c,
                "if_owner": if_own,
            })
            perm.insert(ignore_permissions=True)

    # 2. Ensure every invited/linked employee User has the Employee role, Employee.user_id, AND strict User Permission
    admin_roles = {"System Manager", "HR Manager", "HR User"}
    emp_links = {}  # email -> emp_name
    if frappe.db.exists("DocType", "Employee Onboarding Submission"):
        for row in frappe.get_all("Employee Onboarding Submission", fields=["name", "employee_email", "employee"]):
            if row.employee_email:
                emp_links.setdefault(row.employee_email, row.employee)
            if row.employee and row.employee_email and frappe.db.exists("User", row.employee_email):
                cur_uid = frappe.db.get_value("Employee", row.employee, "user_id")
                if not cur_uid:
                    frappe.db.set_value("Employee", row.employee, "user_id", row.employee_email)
    for e_row in frappe.get_all("Employee", fields=["name", "user_id", "personal_email"]):
        uid = e_row.user_id or (e_row.personal_email if e_row.personal_email and frappe.db.exists("User", e_row.personal_email) else None)
        if uid and frappe.db.exists("User", uid):
            emp_links[uid] = e_row.name

    for email, emp_name in emp_links.items():
        if not frappe.db.exists("User", email):
            continue
        u = frappe.get_doc("User", email)
        roles = {r.role for r in u.roles}
        if "Employee" not in roles:
            u.add_roles("Employee")
            roles.add("Employee")
            print(f"  + Granted Employee role to {email}")
        # Strict row-level isolation: non-admin employees can ONLY see their own Employee record & linked docs
        if emp_name and email != "Administrator" and not (admin_roles & roles):
            if not frappe.db.exists("User Permission", {"user": email, "allow": "Employee", "for_value": emp_name}):
                frappe.get_doc({
                    "doctype": "User Permission",
                    "user": email,
                    "allow": "Employee",
                    "for_value": emp_name,
                    "apply_to_all_doctypes": 1,
                }).insert(ignore_permissions=True)
                print(f"  + Created strict User Permission for {email} -> {emp_name}")
    frappe.db.commit()

def sync_all():
    import frappe
    sync_client_scripts()
    sync_print_formats()
    sync_company_logos()
    sync_employee_custom_fields()
    sync_job_offer_custom_fields()
    sync_company_custom_fields()
    sync_onboarding_submission_doctype()
    sync_employee_portal_access()
    frappe.clear_cache()
    print("✓ All custom fixtures synced successfully and cache cleared!")

if __name__ == "__main__":
    import frappe
    site = sys.argv[1] if len(sys.argv) > 1 else "frontend"
    sites_path = "/home/frappe/frappe-bench/sites" if os.path.exists("/home/frappe/frappe-bench/sites") else None
    if sites_path:
        frappe.init(site=site, sites_path=sites_path)
    else:
        frappe.init(site=site)
    frappe.connect()
    sync_all()
