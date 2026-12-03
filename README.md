# CivilHub

CivilHub is a responsive construction marketplace and engineering-services platform. It includes a FastAPI REST API, browser frontend, SQLAlchemy database models, password-hashed accounts, quotation and service request forms, supplier applications, and an administrator dashboard.

## Run locally

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

   On Windows, activate with `.venv\Scripts\activate`.

3. Install backend dependencies from the repository root:

   ```bash
   pip install -r backend/requirements.txt
   ```

4. (Optional) Set an administrator password before starting. If using the default local SQLite database and no password is supplied, CivilHub generates a one-time administrator password and prints it in the server terminal. You can set `ADMIN_PASSWORD` later to replace it. In SQLite development mode, the forgot-password form provides a one-time reset code in its response. For deployed systems, configure SMTP so reset codes are emailed rather than returned by the API.

   ```bash
   export ADMIN_EMAIL=admin@example.com
   export ADMIN_PASSWORD='use-a-unique-strong-password'
   export SMTP_HOST=smtp.example.com
   export SMTP_PORT=587
   export SMTP_USERNAME='civilhub@example.com'
   export SMTP_PASSWORD='your-smtp-password'
   export SMTP_FROM='civilhub@example.com'
   ```

5. Start the backend from its folder:

   ```bash
   cd backend
   uvicorn main:app --reload
   ```

6. Visit `http://127.0.0.1:8000`. Interactive API documentation is at `http://127.0.0.1:8000/docs`.

The default database is `civilhub.db` (SQLite). Sample construction listings are added automatically on first startup.

## MySQL configuration

Create a database and application user in MySQL, then set `DATABASE_URL` before starting. The SQLAlchemy MySQL/PyMySQL driver is included in `requirements.txt`.

```bash
export DATABASE_URL='mysql+pymysql://civilhub_user:your-password@127.0.0.1:3306/civilhub?charset=utf8mb4'
export ADMIN_EMAIL=admin@example.com
export ADMIN_PASSWORD='use-a-unique-strong-password'
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

Use a secret manager for database credentials, SMTP credentials, and administrator passwords in deployment. Set `SMTP_SSL=true` when using implicit TLS (otherwise the app uses STARTTLS). Without SMTP configured, password recovery is only available with SQLite development mode. Do not use the generated local SQLite database or development credentials as a production database. Back up the MySQL database and persist the `uploads/` directory.

## Deploy

Deploy to a Python 3.10+ host or container with a persistent MySQL database. Install `backend/requirements.txt`, configure `DATABASE_URL`, `ADMIN_EMAIL`, and a strong `ADMIN_PASSWORD`, set the backend working directory to `backend/`, then run:

```bash
uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
```

Terminate TLS at the hosting platform or a reverse proxy, restrict database network access, and mount persistent storage for supplier uploads. The backend serves the frontend files from the sibling `frontend/` directory. The app creates its tables at startup; use a migration tool such as Alembic before making schema changes to production.

## Included workflows

- Search and filter sample marketplace listings; open product details and prepare an inquiry.
- Submit quotation and engineering service requests; administrators can review submissions.
- Register, sign in, and sign out with role-based access and PBKDF2-HMAC-SHA256 password hashes.
- Apply to become a supplier with optional logo/supporting-document uploads (5 MB maximum per file).
- Review supplier applications, approve suppliers, inspect registered users and requests, and create, update, or remove product listings from the admin dashboard.
- Approved supplier accounts can create and manage their own listings through the website or REST API.
