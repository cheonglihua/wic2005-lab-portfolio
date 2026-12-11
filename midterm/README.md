# WIC2005 midterm — inventory API server

Independent WSGI server implementing the midterm specification. Public reads, bearer-authenticated writes, personalized seed inventory, stable pagination, idempotency, rate limiting, dynamic token expiry, and OpenAPI 3.

## Deployment

Render Free Web Service; branch main; auto-deploy disabled. Build command: pip install -r midterm/requirements.txt. Start command: gunicorn --chdir midterm app:app --workers 1 --worker-class sync --threads 1 --bind 0.0.0.0:$PORT.

Set STUDENT_MATRIC privately in Render's environment settings. Never commit the full matric number, generated password, or token. The server derives its own personal settings from the lecturer's variant script. Keep the service available until marking finishes (allow until 14 December); do not change or redeploy after the deadline.

Use the lecturer's selfcheck.py from your own laptop for identity and reachability. Review the private submission ZIP for contract tests. The OpenAPI document is available at /api/v1/openapi.json.

## AI declaration

**Declared level: Level 3 (Open), for the WIC2005 midterm assignment.**

**Tool:** ChatGPT / Codex.

AI was used to interpret the API specification, discuss server-side approaches, and assist with implementation, debugging, automated testing, OpenAPI documentation, and Render deployment. The final design choices, reviewing and rerunning the work, and explaining the submitted results remain my responsibility under the [course AI-use policy](https://firdaussahran.github.io/wic2005/#ai-use).
