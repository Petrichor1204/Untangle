# Untangle

Untangle is a consultation and intake app for textured-hair stylists. Clients fill out a short hair questionnaire before their appointment, and the stylist gets a full hair profile with an estimated service time and price range before anyone sits in the chair.

It helps avoid:

- short bookings for long or dense hair
- clients arriving with hair that isn't washed or detangled
- pricing by guesswork mid-appointment
- finding chemical damage only once the service has started

## How it works

1. The stylist signs up, chooses a link name, and adds services with a base price and time.
2. The stylist shares their intake link, `<your-site>/intake/<link-name>`, with clients.
3. The client picks a service, enters their appointment time, and completes the questionnaire. No account is needed.
4. Untangle estimates the service time, extra prep time, and price range from the client's answers.
5. The stylist reviews the intake on their dashboard and responds. The client is told by email.

## Using the app

### For stylists

1. Go to `/signup` and create an account. Passwords need at least 8 characters, with an uppercase letter, a lowercase letter, and a number.
2. Add your services during onboarding. You can change them later under **Services**.
3. Copy your intake link from the dashboard and send it to clients.
4. Open a submitted intake to see the hair profile and estimate, then choose to:
   - confirm the appointment
   - confirm it with an adjusted price
   - reschedule
   - request prep, with a note for the client

You'll get an email when a client submits an intake, and a reminder if one is still waiting for your response after 48 hours.

### For clients

Open the link from your stylist, choose a service, and enter your name, email, and appointment time. The form takes about 3 minutes:

| Step | What it asks |
|---|---|
| Hair details | Length, density, porosity, strand thickness, condition |
| Hair history | Last relaxer, color, and heat styling; breakage |
| Preparation | Whether hair will be washed, detangled, and product-free |
| Goals | Inspiration link, preferred duration, scalp concerns |
| Review | A summary to check before submitting |

You'll see the estimate as soon as you submit. The stylist sets the final price. You'll get an email when they respond, and a reminder 24 hours before your appointment.

## Try it locally

You need Node.js 18+ and Python 3.11+. No API keys or database setup are required.

Start the backend:

```bash
git clone https://github.com/Petrichor1204/Untangle.git
cd Untangle/backend
bash start.sh
```

In a second terminal, start the frontend from the `Untangle` folder:

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) and sign up as a stylist to get started. Emails are printed in the backend terminal instead of being sent.

### Frontend settings

These are optional and go in `.env.local` in the project root. They are included in the browser bundle, so never put secrets in them.

| Variable | Purpose | Default |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | Backend address | `http://localhost:8000` |
| `NEXT_PUBLIC_SENTRY_DSN` | Turns on error tracking | Off |
| `NEXT_PUBLIC_POSTHOG_KEY` | Turns on product analytics | Off |

## Built with

- **Frontend:** Next.js 14, React, and Tailwind CSS, in `app/` and `lib/`
- **Backend:** FastAPI and SQLAlchemy, with SQLite by default, in `backend/`

See the [backend README](backend/README.md) for the API reference, estimate rules, emails, backend settings, migrations, and tests.

## License

MIT
