# Open Creative Workflow AI

An early-stage open-source toolkit for creative teams, designers, marketing professionals and small businesses. It combines a practical work tracker, local machine-learning classification, explainable task assignment, and automated workflow reporting with human oversight.

**Current development milestone: v0.6 — Automated Workflow Reporting**

[Try the live Streamlit app](https://open-creative-workflow-ai.streamlit.app/) · [Versioned releases](https://github.com/kkvysakhh/open-creative-workflow-ai/releases) · [MIT License](LICENSE)

## Why this project exists

Creative teams spend significant time organizing work requests, assigning tasks, tracking deadlines, following up on artwork and approvals, and preparing reports. This project is inspired by practical creative operations challenges and aims to make the process more accessible, transparent and efficient without requiring paid AI APIs.

## What you can do today

| Module | Features |
| --- | --- |
| Work management | Create, edit, assign and track tasks; categories, deadlines, priority and status. |
| Workflow analytics | Filter work, view status/category charts, team workload and completion metrics; download CSV reports. |
| Secure workspace | Email authentication and per-user permanent task storage using Supabase; guest records are temporary. |
| AI work request assistant (v0.4) | Local Naive Bayes text classifier using synthetic creative-work examples, suggested role, editable draft and required human approval before creation. |
| Intelligent task assignment (v0.5) | Skill, availability, task-count capacity, workload and deadline-aware suggestions; explicit selection and approval before assignment. |
| Automated workflow reporting (v0.6) | Current-state summaries, inclusive deadline windows (day/week/month/custom), status/category and team breakdowns, attention list, executive-summary text export and attention CSV export. |

## Quick start: try the live app

1. Open the [live application](https://open-creative-workflow-ai.streamlit.app/).
2. Choose **Continue as Guest** to explore without creating an account. Use fictional data only. Confirm data import in the sidebar and select **Load Demo Data** for a sample workspace.
3. Use **Create a Work Request**, or describe work in **AI Work Request Assistant** and review and approve its suggestion.
4. Select an unassigned Pending task in **Intelligent Task Assignment**. Review candidates, choose one and explicitly approve assignment.
5. Open **Automated Workflow Reporting**, choose a deadline reference date and window, and review the summary, attention items, charts and downloads.
6. For permanent task storage, use the authenticated workspace. Guest records and in-session team profiles do not persist after the session ends.

## Technology and repository structure

- Python and Streamlit: interactive user interface and workflow logic.
- Pandas: analytics and tables.
- Supabase: authentication and persistent task storage.
- Python standard library: local classification, assignment and reporting engines; no external AI inference API required.

| File | Purpose |
| --- | --- |
| app.py | Streamlit workspace, tracker, assistants and dashboards |
| auth.py | Supabase authentication |
| database.py | Authenticated task storage operations |
| creative_classifier.py | Local Naive Bayes classification |
| assignment_engine.py | Explainable candidate ranking |
| reporting_engine.py | Read-only snapshot reports and export helpers |
| test_assignment_engine.py | Assignment engine regression tests |
| test_reporting_engine.py | Reporting engine regression tests |
| data/sample_tasks.csv | Fictional sample work records |
| requirements.txt | Python dependencies |

## Run locally

Use Python 3.11 or a compatible newer version. Clone this repository and install the dependencies:

    git clone https://github.com/kkvysakhh/open-creative-workflow-ai.git
    cd open-creative-workflow-ai
    python -m pip install -r requirements.txt

The app expects a configured Supabase project with email authentication and a tasks table with per-user row-level security. A complete standalone database migration is not yet published. If you already have a compatible project, configure local Streamlit secrets (.streamlit/secrets.toml) using placeholders below, replacing them only on your own machine:

    SUPABASE_URL = "https://YOUR-PROJECT.supabase.co"
    SUPABASE_KEY = "YOUR-PUBLISHABLE-OR-ANON-KEY"

Never commit credentials, private data, or a service-role key. Keep row-level security enabled. Use the hosted guest demo if you do not yet have a compatible secure project.

    streamlit run app.py

## Automated checks

Run the reproducible standard-library tests:

    python -m unittest test_assignment_engine test_reporting_engine -v

The assignment suite contains 16 tests and the reporting suite contains 18 tests. They use fictional inputs, including capacity limits, deadline conflicts, empty reports, inclusive dates, attention deduplication and CSV formula-injection protection. They do not measure model prediction accuracy or production usage.

## Security, privacy and human oversight

- The public demonstration contains fictional data only. Do not enter confidential business or personal information in guest mode.
- Authenticated task reads and writes use the current user's workspace and Supabase row-level security. Authentication and storage configuration are not changed by the reporting engine.
- The local classifier recommends a category and professional role; the user reviews and approves the actual record. The assignment engine does not automatically select or save a candidate.
- Reports are generated on demand from the current workspace, are read-only and are not automatically sent or scheduled. Downloaded reports can contain private task details and should be handled accordingly.
- No real company or employee dataset, credentials, or proprietary artwork is included.

## Current limitations

- This is an early-stage project, not a production staffing or monitoring system. The small synthetic classifier dataset is not a validated accuracy benchmark.
- Assignment capacity is measured in active task counts, not estimated work hours. Team profiles are session-only and recommendations need human verification.
- A report date window filters existing task deadlines. It does not reconstruct historical task creation, status changes or completion events. The completion rate measures current statuses in the selected records.
- CSV and text exports are available; visual file exports, historical analytics, permanent team profiles and automated delivery are future improvements.

## Development roadmap

- v0.1 — Foundation, task tracker and public demo.
- v0.2 — Workflow analytics, sample dataset, filters and CSV reporting.
- v0.3 — Supabase authentication, permanent storage and user isolation.
- [v0.4.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.4.0) — Local task classification with human approval.
- [v0.5.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.5.0) — Intelligent task assignment with human approval and reproducible tests.
- v0.6 — Automated workflow snapshot reporting and safe exports.
- Future — Artwork revision and proof tracking, historical status analytics, persistent team configuration, visual exports, and accessibility improvements.

## Contributing

Feedback, bug reports, documentation improvements and small feature proposals are welcome. Open an issue describing the problem, expected behavior and reproducible steps; use fictional data in any example. For code changes, create a branch, run the tests, and open a pull request describing the change and its limitations. Please do not publish real credentials, business records or employee information.

## License

MIT — see [LICENSE](LICENSE). The project retains its original vision of accessible, explainable and privacy-conscious creative workflow automation.
