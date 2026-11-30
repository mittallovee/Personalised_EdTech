// Standard browser protections sent with every page (M7 security checklist).
//
// - Nothing may put this app inside a frame on another site (clickjacking): X-Frame-Options and the
//   CSP `frame-ancestors` directive say the same thing for old and new browsers. This CSP has no other
//   directive on purpose: a full script policy needs per-request nonces and is a separate piece of work.
// - `nosniff` stops a browser from guessing a file's type; the referrer policy keeps the full address
//   (which can hold a question or file id) from leaving the site; the permissions policy turns off
//   features the app never uses.
// - HSTS (always use https) is NOT here: it must only be sent over https, so the HTTPS proxy sends it
//   (infra/aws/Caddyfile). Locally the app runs on plain http.
export const securityHeaders: { key: string; value: string }[] = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Content-Security-Policy", value: "frame-ancestors 'none'" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
  },
];
