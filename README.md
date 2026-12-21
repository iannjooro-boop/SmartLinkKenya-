# Smart Link Kenya Portal — starter MVP

A responsive Flask portal with:
- Public organisation landing page and four programme pillars
- Member registration and login
- Member dashboard with persistent records
- Partnership enquiry form
- Administrator dashboard for members, records and partnership enquiries
- Password hashing and CSRF protection

## Run locally
1. Install Python 3.10+.
2. Create and activate a virtual environment.
3. Run `pip install -r requirements.txt`.
4. Set a strong secret key:
   - macOS/Linux: `export SECRET_KEY='a-long-random-secret'`
   - PowerShell: `$env:SECRET_KEY='a-long-random-secret'`
5. Run `flask --app app run`.
6. Open `http://127.0.0.1:5000`.

SQLite data is stored in `instance/smart_link_kenya.db` and persists between local restarts.

## Create the first administrator
Set environment variables `ADMIN_NAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD` (12+ characters), then run:
`flask --app app create-admin`

Do not publish default secrets. Use HTTPS, a managed PostgreSQL database, secure environment variables, automated encrypted backups, monitoring, and a production WSGI server before public launch.

## Important before public launch
This is a working starter MVP, not a registered or hosted service. It does not process deposits, payments, loans, investments, identity verification, or regulated financial activity. Investment information is educational only. Add a privacy notice, terms, consent and retention policy, data-protection review, access controls, incident response and appropriate Kenyan regulatory/legal review before collecting real member data. Configure email verification, password reset, rate limiting, audit logs and database backup/restore testing before production.
