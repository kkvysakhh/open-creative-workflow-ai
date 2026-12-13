# Fresh installation (v1.0.0)

## Try it locally without an account

Install Git and Python 3.12. From a terminal:

```sh
git clone https://github.com/kkvysakhh/open-creative-workflow-ai.git
cd open-creative-workflow-ai
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-lock.txt
python -m pip check
python -m streamlit run app.py
```

On Windows, replace the venv creation and activation commands with
`py -3.12 -m venv .venv` and `.venv\Scripts\Activate.ps1` in PowerShell.
The lock was generated on Python 3.12/Linux; equivalent installs on other OSes
should be tested before claiming support. Python 3.14 is also verified by the Linux CI matrix. Open the local URL shown by Streamlit,
choose Continue as Guest and load fictional demo data. No Supabase credentials
or external AI API are required for guest mode.

## Optional persistent workspace

**Only for a brand-new, empty Supabase project. Do not run the fresh schema
on an existing workspace.** Review and run `schema_v10_fresh.sql` in the
Supabase SQL editor, then review and apply `migration_v07.sql` once. The
base schema refuses to modify an existing tasks or artwork_events table.
Configure email authentication, your site's URL and allowed redirect URL in
Supabase. Email verification behavior depends on your project settings.

Create a local .streamlit/secrets.toml (excluded by .gitignore):

```toml
SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
SUPABASE_KEY = "YOUR-PUBLISHABLE-OR-ANON-KEY"
```

Use only the project's publishable or legacy anon key, **never** a service-role
or secret key. For Streamlit hosting, enter these same fields in the app's
private Secrets settings rather than committing that file. Keep RLS enabled.
Restart the application and test with fictional records in two independent
accounts. Verify that each can read and update its own tasks and read/append its own
artwork history, but not the other account's records. Never use confidential data in examples.

## Run automated checks

```sh
python -m unittest discover -v
python -m compileall -q .
```

The GitHub workflow installs the lock on Python 3.12 and 3.14 and runs these checks plus a disposable
PostgreSQL 16 SQL isolation test. The SQL authentication stub is **CI-only**:
it simulates identity claims and is not a Supabase authentication implementation.
Never run it or the synthetic role test against a deployed Supabase project.
The SQL tests exercise policies and grants, but are not substitutes for live
authenticated RLS and configuration verification.

If login is unavailable or no secrets are configured, use guest mode. Guest
records are temporary and are not copied into a signed-in workspace. Report
reproducible issues using fictional inputs and no tokens or secret values.
