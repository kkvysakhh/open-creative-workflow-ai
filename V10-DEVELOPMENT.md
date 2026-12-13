# v1.0 development checkpoint — December 13, 2026
Base: public v0.9.0 release, commit a77f4f5. Overlay these files on that release for review.
- 159 Python tests passed (148 existing + 11 new) using Python 3.12.16 with the exact dependency lock. pip check and Python compilation passed.
- Actual PostgreSQL 16.2 standalone backend created both schemas and rejected a repeated fresh install. Normal server sockets were disallowed in this environment; standalone mode bypasses RLS and cannot establish role isolation. Full two-identity SQL verification is pending CI on normal PostgreSQL and live two-account verification is pending deployment approval.
- GitHub Actions workflow drafted, not yet committed or run on GitHub.
- Streamlit guest smoke test demonstrated 15 fictional records and no task creation without human approval. No network calls from guest mode; application-layer mocked owner checks passed.
- No production changes, migrations, credential access, release, or deployment performed.
- pgserver was only a temporary local validation tool and is not an application dependency.
