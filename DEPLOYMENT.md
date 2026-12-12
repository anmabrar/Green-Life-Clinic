# Deployment guide

Everything below needs **your own accounts** (GitHub, hosting, email). The project is already prepared:
`requirements.txt`, `build.sh`, `render.yaml`, `Procfile`, WhiteNoise for static files, database from `DATABASE_URL`.

## 1. Push to GitHub
The local repository already has one commit per major step (`git log --oneline`).
1. On github.com click **New repository** (name e.g. `green-life-clinic`, leave it empty: no README, no .gitignore).
2. In the project folder:
```
git remote add origin https://github.com/<your-username>/green-life-clinic.git
git branch -M main
git push -u origin main
```
3. Check on GitHub that `venv/`, `db.sqlite3` and `.env` are **not** there (they are in `.gitignore`).
4. Put the repository link in your submission.

## 2. Email service (for activation and notification emails)
Example with Gmail: turn on 2-Step Verification, then create an **App Password**
(Google Account > Security > App passwords). Use it as `EMAIL_HOST_PASSWORD`
(never your normal password). `EMAIL_HOST_USER` is your Gmail address.

## 3A. Host on Render (recommended)
1. Create an account at render.com and connect your GitHub account.
2. **New > Blueprint** > choose the repository. Render reads `render.yaml`
   (web service + free PostgreSQL database).
3. When asked, fill in:
   * `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD` – your admin login
   * `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `DEFAULT_FROM_EMAIL` – from step 2
4. Click **Apply**. The first build takes a few minutes. `build.sh` installs packages, collects static files,
   migrates the database, loads the sample doctors and creates the admin account.
5. Open `https://<your-service>.onrender.com/` (website) and `/api/doctors/` (API).

Notes: the free web service sleeps after inactivity (first request is slow) and the free database expires
after about 30 days – check Render's current free-plan rules before your assessment.

## 3B. Alternative: PythonAnywhere (free, no card)
1. Sign up at pythonanywhere.com > **Consoles > Bash**:
```
git clone https://github.com/<your-username>/green-life-clinic.git
cd green-life-clinic
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_demo && python manage.py createsuperuser
python manage.py collectstatic --noinput
```
2. **Web > Add a new web app > Manual configuration** (match the Python version of your venv).
3. Virtualenv path: `/home/<user>/green-life-clinic/venv`. Source code: `/home/<user>/green-life-clinic`.
4. Edit the WSGI file: add the project path to `sys.path`, set
   `os.environ["DJANGO_SETTINGS_MODULE"] = "clinic_project.settings"`, and the variables
   `DJANGO_DEBUG=False`, `DJANGO_SECRET_KEY=<long random text>`, `DJANGO_ALLOWED_HOSTS=<user>.pythonanywhere.com`,
   `SITE_URL=https://<user>.pythonanywhere.com`, plus the email variables, then
   `from django.core.wsgi import get_wsgi_application; application = get_wsgi_application()`.
5. **Static files**: URL `/static/` > directory `/home/<user>/green-life-clinic/staticfiles`.
6. Press **Reload**. (Free accounts can send email only through Gmail's SMTP.)

## 4. Check the live site (show these to the assessor)
* `/` , `/doctors/` – website
* `/api/doctors/` – API list (5 per page), `/api/doctors/?search=eye&is_available=true`
* `/api/token/` – token; add a doctor with the token; try DELETE with a normal user (403) and with admin (204)
* Register a patient > open the activation email link > log in > request an appointment >
  approve it as admin > the patient receives the notification email.
