# Security
- SARVAM_API_KEY stays server-side; never commit it (see .env.example).
- Production: BVQ_REQUIRE_AUTH=1 + BVQ_STAFF_KEY; doctor actions need
  X-Role: doctor|admin and the staff key. Rate limiting per IP (BVQ_RATE_LIMIT).
- No real patient data in this repo; dataset is synthetic and labelled.
- Triage prioritises only; a human doctor approves every callback.
