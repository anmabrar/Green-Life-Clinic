# Green Life Clinic – Patient and Appointment Request System (Job 02)

## Setup
```
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```
`db.sqlite3` already contains the sample data. To rebuild it from scratch:
```
python manage.py migrate
python manage.py shell < shell_commands.txt
```
To restore the backup: `python manage.py migrate` then `python manage.py loaddata db_backup.json`
Run the tests: `python manage.py test`

## Demo accounts
| Role | Username | Password |
|---|---|---|
| Staff / admin | admin | Admin@12345 |
| Patient | patient1 | Patient@12345 |

## Main URLs (namespace `clinic`)
| URL | Who | Purpose |
|---|---|---|
| / , /doctors/ , /doctors/<id>/ , /departments/<slug>/ , /about/ , /enquiry/ | everyone | Job 01 pages (now from the database) |
| /register/ , /login/ , logout (POST) | everyone | built-in user management |
| /profile/ | patient | update phone and address only |
| /appointments/new/ , /appointments/ | patient | request / list / cancel pending |
| /manage/doctors/ (+ add, edit, delete) | staff | class-based doctor management |
| /manage/appointments/ | staff | approve / reject requests |
| /admin/ | staff | Django admin |

## Code map
- `clinic/models.py` – Department, Doctor (custom manager `Doctor.available`), PatientProfile, AppointmentRequest
- `clinic/dao.py` – `AppointmentRequestDAO` (CRUD of appointment requests)
- `clinic/forms.py` – registration form (plain Form), model forms, partial profile form
- `clinic/fields.py` – custom `BDPhoneField`;  `clinic/widgets.py` – custom `CurrencyInput` widget (prefix, suffix, min_value, step)
- `clinic/mixins.py` – `StaffRequiredMixin`, `PatientRequiredMixin`
- `shell_commands.txt` – all shell commands used to enter and query the sample data
- `db_backup.json` – database export (`dumpdata`)
