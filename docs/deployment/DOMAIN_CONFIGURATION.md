# Domain Configuration

Do not purchase or modify a custom domain without owner approval.

The Vercel-provided HTTPS URL remains the baseline public access method.
If a custom domain is approved:

1. Add the domain to the correct Vercel project.
2. Verify DNS ownership using the records supplied by Vercel.
3. Confirm HTTPS certificate issuance.
4. Configure canonical redirects and remove mixed HTTP/HTTPS routing.
5. Add the exact HTTPS frontend origin to `CORS_ORIGINS`.
6. Verify preview URLs separately from production.

No domain name is assumed in this repository.
