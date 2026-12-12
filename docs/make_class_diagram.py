import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

fig, ax = plt.subplots(figsize=(16, 10.5))
ax.set_xlim(0, 16); ax.set_ylim(0, 10.5); ax.axis("off")
ROW = 0.36
boxes = {}

def box(key, x, ytop, w, title, fields, color, note=None):
    h = 0.55 + ROW * len(fields) + 0.12
    y = ytop - h
    ax.add_patch(Rectangle((x, y), w, h, fc="white", ec="#222", lw=1.6, zorder=2))
    ax.add_patch(Rectangle((x, ytop - 0.55), w, 0.55, fc=color, ec="#222", lw=1.6, zorder=3))
    ax.text(x + w/2, ytop - 0.28, title, ha="center", va="center", fontsize=12.5, fontweight="bold", zorder=4)
    if note:
        ax.text(x + w/2, ytop + 0.18, note, ha="center", va="bottom", fontsize=8.5, style="italic", color="#444")
    for i, f in enumerate(fields):
        ax.text(x + 0.15, ytop - 0.55 - ROW*(i+0.62), f, ha="left", va="center", fontsize=9.6, family="monospace", zorder=4)
    boxes[key] = (x, y, w, h)

def edge(key, side, frac=0.5):
    x, y, w, h = boxes[key]
    return {"l": (x, y + h*frac), "r": (x + w, y + h*frac), "t": (x + w*frac, y + h), "b": (x + w*frac, y)}[side]

def link(p, q, a, b, via=None, la="1", lb="*"):
    pts = [p] + (via or []) + [q]
    ax.plot([t[0] for t in pts], [t[1] for t in pts], color="#1b4f9c", lw=1.8, zorder=1)
    ax.text(a[0], a[1], la, fontsize=11, fontweight="bold", color="#1b4f9c", ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)
    ax.text(b[0], b[1], lb, fontsize=11, fontweight="bold", color="#1b4f9c", ha="center", va="center",
            bbox=dict(fc="white", ec="none", pad=0.6), zorder=5)

box("dept", 0.4, 9.2, 3.9, "Department", [
    "id : AutoField (PK)", "name : CharField(100) unique", "floor : PositiveSmallInteger",
    "", "slug : property", "doctor_count : (API)"], "#cfe8d5")
box("doc", 5.6, 9.2, 4.6, "Doctor", [
    "id : AutoField (PK)", "name : CharField(120)", "department : FK -> Department",
    "specialization : Medicine|Child|Skin|Eye", "joining_date : DateField",
    "consultation_fee : Decimal(8,2)", "is_available : Boolean",
    "", "objects : DoctorQuerySet", "available : AvailableDoctorManager"], "#cfe8d5")
box("tok", 11.6, 9.9, 3.9, "Token  (authtoken)", [
    "key : CharField (PK)", "user : OneToOne -> User", "created : DateTime"], "#f3dcc4")
box("user", 11.6, 7.4, 3.9, "User  (built-in auth)", [
    "id : AutoField (PK)", "username : unique", "email, first_name, last_name",
    "password (hashed)", "is_active : Boolean", "is_staff : Boolean  (admin)",
    "is_superuser : Boolean"], "#f3dcc4")
box("prof", 11.6, 3.7, 3.9, "PatientProfile", [
    "id : AutoField (PK)", "user : OneToOne -> User", "phone : CharField(15)", "address : TextField"], "#cfe8d5")
box("req", 4.9, 4.2, 5.4, "AppointmentRequest", [
    "id : AutoField (PK)", "patient : FK -> User", "doctor : FK -> Doctor",
    "appointment_date : DateField", "problem : TextField",
    "status : Pending|Approved|Rejected", "created_at : DateTime",
    "unique(patient, doctor, appointment_date)"], "#cfe8d5")

# Department 1 --- * Doctor
p, q = edge("dept", "r", 0.75), edge("doc", "l", 0.85)
link(p, q, (p[0]+0.35, p[1]+0.25), (q[0]-0.35, q[1]+0.25), via=[(p[0]+0.6, p[1]), (p[0]+0.6, q[1])])
ax.text(2.95, 9.55, "", fontsize=1)
# Doctor 1 --- * AppointmentRequest
p, q = edge("doc", "b", 0.5), edge("req", "t", 0.5)
link(p, q, (p[0]+0.3, p[1]-0.3), (q[0]+0.3, q[1]+0.3))
# User 1 --- * AppointmentRequest
p, q = edge("user", "l", 0.12), edge("req", "r", 0.55)
link(p, q, (p[0]-0.3, p[1]+0.22), (q[0]+0.3, q[1]+0.22), via=[(11.1, p[1]), (11.1, q[1])])
# User 1 --- 1 PatientProfile
p, q = edge("user", "b", 0.5), edge("prof", "t", 0.5)
link(p, q, (p[0]+0.3, p[1]-0.3), (q[0]+0.3, q[1]+0.3), lb="1")
# User 1 --- 1 Token
p, q = edge("tok", "b", 0.5), edge("user", "t", 0.5)
link(p, q, (p[0]+0.3, p[1]-0.18), (q[0]+0.3, q[1]+0.18), la="1", lb="1")

# relationship captions

rels = ("Relationships\n\n"
        "Department 1 --- * Doctor\n    (department.doctors)\n\n"
        "Doctor 1 --- * AppointmentRequest\n    (doctor.appointment_requests)\n\n"
        "User 1 --- * AppointmentRequest\n    (user.appointment_requests)\n\n"
        "User 1 --- 1 PatientProfile\n    (user.patient_profile)\n\n"
        "User 1 --- 1 Token\n    (user.auth_token)")
ax.text(0.4, 6.2, rels, fontsize=10, va="top", family="monospace",
        bbox=dict(fc="#f7f7f7", ec="#999", pad=8))
ax.text(8, 10.25, "Green Life Clinic – Class Diagram", ha="center", fontsize=16, fontweight="bold")
ax.text(0.4, 0.35, "Legend:  1 = one,  * = many.   Green = clinic app models,  orange = Django built-in models.   (API) / property = derived, not stored.", fontsize=9.5, color="#333")
plt.savefig("docs/class_diagram.png", dpi=130, bbox_inches="tight", facecolor="white")
