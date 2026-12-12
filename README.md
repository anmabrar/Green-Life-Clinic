# Green Life Clinic – REST API and Online Deployment (Job 03)

Django project for the clinic: doctor directory (Job 01) + patients and appointment requests (Job 02)
+ **REST API, email activation/notification and deployment files (Job 03)**.

## Run locally
```
python -m venv venv
venv\Scripts\activate           # Windows   (Linux/Mac: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo      # sample departments and doctors (9 doctors -> 2 API pages)
python manage.py createsuperuser
python manage.py runserver
```
Website: http://127.0.0.1:8000/  ·  API: http://127.0.0.1:8000/api/  ·  Admin: http://127.0.0.1:8000/admin/

Run the tests (43): `python manage.py test`

## REST API (`/api/`)
| Method | URL | Who can use it |
|---|---|---|
| GET | `/api/departments/` , `/api/departments/<id>/` | anyone |
| GET | `/api/doctors/` , `/api/doctors/<id>/` | anyone |
| POST | `/api/departments/` , `/api/doctors/` | user with a token |
| PUT / PATCH | `/api/departments/<id>/` , `/api/doctors/<id>/` | user with a token |
| DELETE | `/api/doctors/<id>/` (and departments) | **admin (staff) only** |
| POST | `/api/token/` (username + password) | gets the user's token |

<img width="1638" height="1080" alt="class_diagram" src="https://github.com/user-attachments/assets/9cd9a298-15f2-4af5-8226-d3908019856d" />


Doctor list options:
* **search** (name or department): `/api/doctors/?search=rafiq`
* **filter**: `?specialization=Skin` · `?is_available=true` · `?department=1`
* **ordering**: `?ordering=consultation_fee` or `?ordering=-joining_date`
* **pagination**: 5 per page, `?page=2` (response has `count`, `next`, `previous`, `results`)

Example with curl:
```
# 1. get a token
curl -X POST http://127.0.0.1:8000/api/token/ -d "username=patient1" -d "password=Patient@12345"
# 2. add a doctor
curl -X POST http://127.0.0.1:8000/api/doctors/ \
  -H "Authorization: Token <your-token>" -H "Content-Type: application/json" \
  -d '{"name":"Dr. New","department":1,"specialization":"Eye","joining_date":"2021-05-05","consultation_fee":"700.00","is_available":true}'
# 3. read with search + filter
curl "http://127.0.0.1:8000/api/doctors/?search=eye&is_available=true"
```
(On Windows `cmd`, use Postman, or put the JSON in a file and send it with `-d @doctor.json`.)

## Emails
* **Activation:** a new patient account is inactive until the link in the email is opened.
* **Notification:** the patient is emailed when staff approve or reject an appointment request
  (works from the staff page, the Django admin, the DAO class and the API).
* Without email settings, emails are **printed in the terminal** running the server (console backend).
  For real emails set `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` (and optionally `EMAIL_HOST`, `EMAIL_PORT`,
  `DEFAULT_FROM_EMAIL`, `SITE_URL`) – see `DEPLOYMENT.md`.

## Documents
* Class diagram: `docs/class_diagram.png` (Mermaid source: `docs/class_diagram.md`)
* Deployment guide (GitHub + Render / PythonAnywhere): `DEPLOYMENT.md`
* Git history: `git log --oneline`

## Environment variables
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG` (True/False), `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`,
`DATABASE_URL`, `SITE_URL`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_HOST`, `EMAIL_PORT`, `DEFAULT_FROM_EMAIL`.

## Demo accounts (local database only)
| Role | Username | Password |
|---|---|---|
| Admin | admin | Admin@12345 |
| Patient | patient1 | Patient@12345 |
