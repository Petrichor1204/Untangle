import * as Sentry from "@sentry/nextjs"
import posthog from "posthog-js"

const dsn = process.env.NEXT_PUBLIC_SENTRY_DSN

Sentry.init({
  dsn,
  enabled: !!dsn,
  environment: process.env.NEXT_PUBLIC_SENTRY_ENVIRONMENT || "development",
  tracesSampleRate: 0,
  replaysSessionSampleRate: 0,
  replaysOnErrorSampleRate: 0,
})

// PostHog product analytics. No-op when the key is unset (local dev default).
const posthogKey = process.env.NEXT_PUBLIC_POSTHOG_KEY
if (posthogKey) {
  posthog.init(posthogKey, {
    api_host: process.env.NEXT_PUBLIC_POSTHOG_HOST || "https://us.i.posthog.com",
    // Only create person profiles for identified users (stylists), not every
    // anonymous client filling out an intake form.
    person_profiles: "identified_only",
    // We fire $pageview manually from the App Router (see app/providers.js);
    // PostHog's automatic SPA pageview detection doesn't fit Next navigation.
    capture_pageview: false,
    // Session replay stays off for now — intake forms carry sensitive client
    // hair/health data we'd need to mask first.
    disable_session_recording: true,
  })
}

export const onRouterTransitionStart = Sentry.captureRouterTransitionStart
