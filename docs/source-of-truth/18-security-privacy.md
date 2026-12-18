# 18 · Security & Privacy

[Gashto v2](../../SOURCE_OF_TRUTH.md) · [Previous](17-background-services.md) · [Next](19-testing-validation.md)

[CookieJWT](../../backend/core/accounts/authentication.py) enforces CSRF on cookie-authenticated requests. The [browser client](../../frontend/src/services/api.ts) includes credentials, obtains a CSRF token for writes and coordinates refresh attempts. A 403 clears the cached CSRF token.

```mermaid
sequenceDiagram
  participant B as Browser
  participant A as Django
  participant P as Configured provider
  B->>A: GET csrf/
  A-->>B: CSRF token and cookie
  B->>A: POST register/ with CSRF
  A->>P: Request verification delivery
  A-->>B: Accepted
  B->>A: POST otp/verify/ in same browser
  A-->>B: Session cookies on success
  B->>A: Authenticated request
  alt Eligible 401
    B->>A: POST token/refresh/
    A-->>B: Rotated cookies on success
    B->>A: Retry once
  end
```

[Settings](../../backend/core/core/settings.py) require distinct application and OTP secrets of at least 50 characters. Default OTP lifetime is 300 seconds with a 60-second resend interval. [Delivery](../../backend/core/accounts/services.py) needs a configured provider. In-memory email is for tests. An empty SMS provider cannot deliver a code. Actual external delivery remains UNKNOWN.

Keep cookies, tokens, contact details, private source JSON, media and dumps out of documentation and logs. Verify cross-account access with synthetic users. Use the [controlled media view](../../backend/core/common/media.py). Before exposing a deployment, verify TLS, origin and proxy handling, staff access, secret rotation, throttling and recovery using the [security guide](../SECURITY.md).
