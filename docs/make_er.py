"""Regenerates er_diagram.png (needs the `graphviz` Python package and the Graphviz `dot` program)."""
import graphviz

g = graphviz.Digraph("ER", format="png")
g.attr(rankdir="LR", splines="true", nodesep="0.5", ranksep="1.0", dpi="150", bgcolor="white",
       label="ER Diagram - RK Hospital Management System", labelloc="t", fontsize="20", fontname="Helvetica-Bold")
g.attr("node", shape="plain", fontname="Helvetica")
g.attr("edge", fontname="Helvetica", fontsize="11", color="#1f5fbf", arrowhead="none")


def table(name, rows, head="#0b2150"):
    html = '<<table border="1" cellborder="0" cellspacing="0" cellpadding="4" color="#0b2150">'
    html += f'<tr><td bgcolor="{head}" colspan="2"><font color="white"><b>{name}</b></font></td></tr>'
    for key, col in rows:
        bg = "#fde4ee" if "PK" in key or "FK" in key else "white"
        html += (f'<tr><td bgcolor="{bg}" align="left">{("<b>" + key + "</b>") if key else "&nbsp;"}</td>'
                 f'<td align="left" bgcolor="{bg}">{col}</td></tr>')
    g.node(name, html + "</table>>")


table("User", [("PK", "id"), ("UQ", "username"), ("", "first_name / last_name"), ("", "email, phone"),
               ("", "role (admin/doctor/nurse/compounder/patient)")], "#e0457b")
table("Department", [("PK", "id"), ("UQ", "name"), ("", "floor (def 0)"), ("", "description")], "#e0457b")
table("DoctorProfile", [("PK", "id"), ("FK,UQ", "user_id"), ("FK", "department_id (null)"), ("", "specialization"),
                        ("CK", "consultation_fee &gt;= 0 (def 500)"), ("", "available_days, start/end time"),
                        ("", "is_available")])
table("PatientProfile", [("PK", "id"), ("FK,UQ", "user_id"), ("", "age, gender, blood_group"), ("", "address"),
                         ("", "emergency_contact")], "#e0457b")
table("StaffProfile", [("PK", "id"), ("FK,UQ", "user_id"), ("", "shift"), ("", "qualification")])
table("Appointment", [("PK", "id"), ("FK", "patient_id"), ("FK", "doctor_id"), ("", "date, time"), ("", "reason"),
                      ("", "status (def Pending)"), ("UQ*", "(doctor, date, time) if not cancelled")], "#e0457b")
table("Prescription", [("PK", "id"), ("FK,UQ", "appointment_id"), ("", "diagnosis, notes"), ("", "created_at")])
table("PrescriptionItem", [("PK", "id"), ("FK", "prescription_id"), ("FK", "medicine_id"), ("", "dosage"),
                           ("CK", "duration_days 1..90"), ("UQ", "(prescription, medicine)")], "#e0457b")
table("Medicine", [("PK", "id"), ("UQ", "name"), ("", "manufacturer"), ("CK", "unit_price &gt;= 0"),
                   ("", "stock_quantity (def 0)")])
table("Bill", [("PK", "id"), ("FK,UQ", "appointment_id"), ("CK", "amount &gt;= 0"),
               ("", "payment_status (def PENDING)"), ("", "payment_mode")], "#e0457b")
table("MedicalFile", [("PK", "id"), ("FK", "patient_id (null)"), ("FK", "uploaded_by_id"), ("", "category"),
                      ("", "title"), ("", "file (upload)")])
table("Ambulance", [("PK", "id"), ("UQ", "vehicle_no"), ("", "kind, driver"), ("", "status")], "#e0457b")
table("SuccessStory", [("PK", "id"), ("FK", "doctor_id (null)"), ("", "title, surgery, story")])
table("Feedback", [("PK", "id"), ("FK", "patient_id (User)"), ("", "rating 1..5"), ("", "message")], "#e0457b")


def rel(a, b, ta, tb, label):
    g.edge(a, b, taillabel=ta, headlabel=tb, label=label, arrowtail="tee", arrowhead="crow", dir="both")


rel("User", "DoctorProfile", "1", "0..1", "is a")
rel("User", "PatientProfile", "1", "0..1", "is a")
rel("User", "StaffProfile", "1", "0..1", "is a")
rel("Department", "DoctorProfile", "1", "N", "has")
rel("PatientProfile", "Appointment", "1", "N", "books")
rel("DoctorProfile", "Appointment", "1", "N", "attends")
rel("Appointment", "Prescription", "1", "0..1", "results in")
rel("Appointment", "Bill", "1", "0..1", "billed by")
rel("Prescription", "PrescriptionItem", "1", "N", "lists")
rel("Medicine", "PrescriptionItem", "1", "N", "prescribed in")
rel("PatientProfile", "MedicalFile", "1", "N", "owns")
rel("DoctorProfile", "SuccessStory", "1", "N", "performed")
rel("User", "Feedback", "1", "N", "writes")
g.render("er_diagram", cleanup=True)
print("ok")
