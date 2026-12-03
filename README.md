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

### Deploy on Railway

1. Sign in to [Railway](https://railway.com/) and create a project from the public `Rigem13/CivilHub` GitHub repository. The included `Dockerfile` and `railway.json` configure the web service.
2. Add a PostgreSQL service to the Railway project.
3. In the web service's variables, set:
   - `DATABASE_URL` to the PostgreSQL service's `DATABASE_URL` reference (select the reference from Railway's variable picker).
   - `ADMIN_EMAIL` to an email address you control.
   - `ADMIN_PASSWORD` to a unique, strong password. Railway provisions the initial admin account on first deployment and updates its password on subsequent starts.
   - Configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM` if you want password-reset emails to work in production.
4. Add a Railway volume mounted at `/app/backend/uploads` to preserve supplier-uploaded documents and logos across deployments.
5. Deploy the service, wait for the `/api/bootstrap` health check to pass, then enable public networking and generate a domain in Railway's **Settings → Networking**.

The app serves the frontend and API from the same public domain. Railway provides HTTPS for its generated domain. Keep the database private to the project and store all credentials in Railway variables, never in the repository. The application creates its tables at startup; use a migration tool such as Alembic before making schema changes to production. SQLite is intended for local development; use Railway PostgreSQL for a deployment.

## Included workflows

- Search and filter sample marketplace listings; open product details and prepare an inquiry.
- Submit quotation and engineering service requests; administrators can review submissions.
- Register, sign in, and sign out with role-based access and PBKDF2-HMAC-SHA256 password hashes.
- Apply to become a supplier with optional logo/supporting-document uploads (5 MB maximum per file).
- Review supplier applications, approve suppliers, inspect registered users and requests, and create, update, or remove product listings from the admin dashboard.
- Approved supplier accounts can create and manage their own listings through the website or REST API.
