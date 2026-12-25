# Untangle Backend

The FastAPI backend for Untangle. It handles stylist accounts, services, client intakes, estimates, and email notifications. For what the app does and how to use it, see the [main README](../README.md).

## Run

Requires Python 3.11+.

```bash
cd backend
bash start.sh
```

The script creates a virtual environment, installs dependencies, applies database migrations, and starts the API at `http://127.0.0.1:8000`. Interactive API docs are at `/docs`.

After the first run, you can also start it by hand:

```bash
./venv/bin/python db_upgrade.py
./venv/bin/uvicorn main:app --reload --port 8000
```

## Configuration

Set these as environment variables or in `backend/.env`. All are optional for local development. Never commit real values.

| Variable | Purpose | Default |
|---|---|---|
| `ENVIRONMENT` | Set to `production` when deploying | `development` |
| `SECRET_KEY` | Signs login tokens; required outside development | None |
| `DATABASE_URL` | Database connection URL | Local SQLite file |
| `FRONTEND_URL` | Base URL for links in emails | `http://localhost:3000` |
| `RESEND_API_KEY` | Sends real email through Resend | Unset; emails print to the terminal |
| `EMAIL_FROM` | Sender address, on a domain verified with Resend | Resend's test sender |
| `RUN_SCHEDULER` | Runs the timed email jobs | `true` |
| `SENTRY_DSN` | Turns on error tracking | Off |
| `POSTHOG_API_KEY` | Turns on product analytics | Off |

Before deploying, set `ENVIRONMENT` and a long, random `SECRET_KEY`. You can generate one with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(48))"
```

To use PostgreSQL, install a driver such as `psycopg2-binary`, which isn't in `requirements.txt`, and set `DATABASE_URL`.

If you run more than one API process, set `RUN_SCHEDULER=false` on all but one.

## API

Endpoints marked "Stylist" need the token from register or login, sent as `Authorization: Bearer <token>`. Stylists can only access their own services and intakes.

| Method | Path | Access | Description |
|---|---|---|---|
| `POST` | `/auth/register` | Public | Create a stylist account |
| `POST` | `/auth/login` | Public | Log in and get a token |
| `GET` | `/stylist/{slug}` | Public | Public profile and services |
| `GET` | `/stylist/me/profile` | Stylist | Get your profile |
| `PUT` | `/stylist/me/profile` | Stylist | Update bio, location, or Instagram |
| `GET` | `/services` | Stylist | List your services |
| `POST` | `/services` | Stylist | Add a service |
| `PUT` | `/services/{id}` | Stylist | Edit a service |
| `DELETE` | `/services/{id}` | Stylist | Delete a service |
| `POST` | `/intake/{slug}/start` | Public | Start an intake and get its token |
| `GET` | `/intake/{token}` | Intake link | Get basic intake details |
| `PUT` | `/intake/{token}/service` | Intake link | Switch to another service before submitting |
| `POST` | `/intake/{token}/submit` | Intake link | Submit the hair profile and get the estimate |
| `GET` | `/dashboard/intakes` | Stylist | List your intakes |
| `GET` | `/dashboard/intakes/{token}` | Stylist | Get one intake with its hair profile and estimate |
| `PATCH` | `/dashboard/intakes/{token}/decision` | Stylist | Respond to an intake and email the client |

Sign-up, login, and intake submission are rate limited. If you get a `429` response, wait a minute and try again.

## Estimates

Estimates use fixed rules, not machine learning. The rules are in [`estimator.py`](estimator.py).

The service's base time and price are multiplied by three factors:

| Factor | Multiplier |
|---|---|
| Length | 0.7 (TWA) to 1.6 (waist or longer); shoulder length is 1.0 |
| Density | 0.85 low, 1.0 medium, 1.3 high |
| Strand thickness | 0.9 fine, 1.0 medium, 1.2 coarse |

Some answers then add time:

| Factor | Added time |
|---|---|
| Condition | 0.5h dry, 0.75h transitioning, 1h damaged |
| Low porosity | 0.25h |
| Relaxer | 0.5h if under 6 months ago, 0.25h if 6–12 months |
| Color | 0.5h if under 3 months ago, 0.25h if 3–6 months |
| Breakage | 0.25h |

The results are:

- **Service time:** the total, rounded to the nearest half hour.
- **Price range:** the multiplied base price plus $20 per added hour, then 10% either side.
- **Prep time:** listed separately. 20 minutes if hair isn't washed, 30 if it isn't detangled, and 10 if it isn't product-free.
- **Complexity score:** a weighted combination of all these factors, up to a maximum of 10.

## Emails

| When | Who gets it | How it is sent |
|---|---|---|
| A client submits an intake | Stylist | Background task after the request |
| The stylist responds to an intake | Client | Background task after the request |
| 24 hours before the appointment, with any unfinished prep steps | Client | Scheduled job, every 15 minutes |
| 48 hours after an intake was started, if it was submitted but is still pending | Stylist | Scheduled job, every hour |

Each timed email is marked as sent before it goes out, so it isn't sent twice. If sending fails, the mark is removed so a later run can try again.

Without a Resend API key, emails are printed in the backend terminal.

## Layout

| Path | Purpose |
|---|---|
| `main.py` | App setup and API routes |
| `auth.py` | Password hashing and login tokens |
| `models.py` | Database models |
| `schemas.py` | Request and response validation |
| `database.py` | Database connection |
| `estimator.py` | Time, price, and complexity rules |
| `email_service.py`, `email_templates.py` | Email sending and content |
| `scheduler.py` | 24-hour reminder and 48-hour follow-up jobs |
| `analytics.py` | Optional product analytics |
| `db_upgrade.py`, `migrations/` | Database migrations |
| `tests/` | Test suite |

## Migrations

Schema changes use Alembic. After editing `models.py`:

```bash
./venv/bin/alembic revision --autogenerate -m "describe the change"
```

Review the new file in `migrations/versions/`, then apply it:

```bash
./venv/bin/python db_upgrade.py
```

`db_upgrade.py` also upgrades databases created before Alembic was added, keeping their data. Run `./venv/bin/alembic check` to confirm the models and database match.

## Tests

```bash
./venv/bin/python -m pytest -q
```

Tests use temporary databases and never send real email. They cover the full intake flow, estimates, access control, scheduled emails, migrations, and rate limits.
