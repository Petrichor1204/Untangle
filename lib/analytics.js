import posthog from 'posthog-js'

// Thin wrapper around posthog-js so callers don't have to guard on whether
// analytics is enabled. When NEXT_PUBLIC_POSTHOG_KEY is unset (local dev),
// PostHog is never initialized and every call here is a no-op.
const enabled = () =>
  typeof window !== 'undefined' && !!process.env.NEXT_PUBLIC_POSTHOG_KEY

export function captureEvent(event, properties) {
  if (!enabled()) return
  posthog.capture(event, properties)
}

// Tie subsequent events to a stylist account. Mirrors the user context we
// already set in Sentry (id / email / role).
export function identifyUser(id, properties) {
  if (!enabled() || !id) return
  posthog.identify(String(id), properties)
}

// Call on logout so a shared device doesn't merge two stylists' activity.
export function resetUser() {
  if (!enabled()) return
  posthog.reset()
}
