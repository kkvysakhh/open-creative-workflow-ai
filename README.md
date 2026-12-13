# Open Creative Workflow AI

An early-stage open-source toolkit for creative teams, designers, marketing professionals and small businesses. It combines a practical work tracker, local machine-learning classification, explainable task assignment, automated workflow reporting, artwork revision and approval management, explainable deadline and workload alerts, and a unified local workflow assistant with human oversight.

**Current release: v1.0.0 — Reproducible and reliable open-source foundation**

[Try the live Streamlit app](https://open-creative-workflow-ai.streamlit.app/) · [Versioned releases](https://github.com/kkvysakhh/open-creative-workflow-ai/releases) · [MIT License](LICENSE)

## Why this project exists

Creative teams spend significant time organizing work requests, assigning tasks, tracking deadlines, following up on artwork and approvals, and preparing reports. This project is inspired by practical creative operations challenges and aims to make the process more accessible, transparent and efficient without requiring paid AI APIs.

## What you can do today

| Module | Features |
| --- | --- |
| Work management | Create, edit, assign and track tasks; categories, deadlines, priority and status. |
| Workflow analytics | Filter work, view status/category charts, team workload and completion metrics; download CSV reports. |
| Secure workspace | Email authentication and per-user permanent task and artwork history storage using Supabase; guest records are temporary. |
| AI work request assistant (v0.4) | Local Naive Bayes text classifier using synthetic creative-work examples, suggested role, editable draft and required human approval before creation. |
| Intelligent task assignment (v0.5) | Skill, availability, task-count capacity, workload and deadline-aware suggestions; explicit selection and approval before assignment. |
| Automated workflow reporting (v0.6) | Current-state summaries, inclusive deadline windows (day/week/month/custom), status/category and team breakdowns, attention list, executive-summary text export and attention CSV export. |
| Artwork and approval management (v0.7) | Per-task revision history, proof references, feedback, explicit human approval, final delivery references, and authenticated permanent storage. |
| Deadline management and workflow alerts (v0.8) | Critical, High and Watch alerts, configurable deadline horizon and workload thresholds, unassigned tasks, proof-review and revision context, and a prioritized action queue. |
| AI-Powered Workflow Assistant (v0.9) | Five predefined modes: workflow summary, attention alerts, workload warnings, new request planning, and unassigned-task review. No automatic writes. |

## Quick start: try the live app

1. Open the [live application](https://open-creative-workflow-ai.streamlit.app/).
2. Choose **Continue as Guest** to explore without creating an account. Use fictional data only. Select **Start with fictional demo data** for a sample workspace, or confirm data import in the sidebar and select **Load Demo Data**.
3. Use **Create a Work Request**, or describe work in **AI Work Request Assistant** and review and approve its suggestion.
4. Select an unassigned Pending task in **Intelligent Task Assignment**. Review candidates, choose one and explicitly approve assignment.
5. Open **Automated Workflow Reporting**, choose a deadline reference date and window, and review the summary, attention items, charts and downloads.
6. Open **Artwork and Approval Management**, select a work request, create a revision, submit a proof filename or reference, request changes or approve, then record final delivery. Each action requires human confirmation. Artwork stages are separate from task statuses.
7. Open **Intelligent Deadline Management and Workflow Alerts**, choose a reference date, lookahead and workload threshold, and review the severity-filtered action queue. Include current artwork review stages when available. Alerts are read-only; make any changes through the original workflow controls.
8. Open **AI-Powered Workflow Assistant** below the assignment module. Select a workflow question or draft a request. Review and approve any creation or assignment through the original v0.4/v0.5 controls; the assistant is read-only.
9. For permanent task and artwork history storage, use the authenticated workspace. Guest records and in-session team profiles do not persist after the session ends.

## Technology and repository structure

- Python and Streamlit: interactive user interface and workflow logic.
- Pandas: analytics and tables.
- Supabase: authentication and persistent task and artwork history storage.
- Python standard library: local classification, assignment, reporting, artwork state-transition and deadline alert engines; no external AI inference API required.

| File | Purpose |
| --- | --- |
| app.py | Streamlit workspace, tracker, assistants and dashboards |
| auth.py | Supabase authentication |
| database.py | Authenticated task storage operations |
| creative_classifier.py | Local Naive Bayes classification |
| assignment_engine.py | Explainable candidate ranking |
| reporting_engine.py | Read-only snapshot reports and export helpers |
| artwork_engine.py | Deterministic artwork revision and approval state machine |
| artwork_ui.py | Streamlit artwork workflow and scoped history storage |
| deadline_engine.py | Deterministic read-only deadline and workload alerts |
| deadline_ui.py | Streamlit alert dashboard and account-scoped artwork context |
| test_deadline_engine.py | Deadline engine regression tests |
| test_deadline_ui.py | Mocked scope, pagination, fallback and UI tests |
| workflow_assistant.py | Unified local workflow question and request-planning engine |
| workflow_assistant_ui.py | Streamlit read-only assistant and scoped artwork adapter |
| test_workflow_assistant.py | 21 assistant engine tests |
| test_workflow_assistant_ui.py | 15 interface and workspace isolation tests |
| migration_v07.sql | Additive artwork events schema, RLS, grants and validation trigger |
| test_artwork_engine.py | Artwork workflow regression tests |
| test_artwork_ui.py | Mocked artwork interface and storage contract tests |
| test_assignment_engine.py | Assignment engine regression tests |
| test_reporting_engine.py | Reporting engine regression tests |
| data/sample_tasks.csv | Fictional sample work records |
| requirements.txt | Exact direct Python dependencies for hosting |
| requirements-lock.txt | Full Python 3.12/Linux dependency lock |
| schema_v10_fresh.sql | Fresh-only tasks schema and ownership policies |
| .github/workflows/ci.yml | Python regressions and isolated PostgreSQL tests |
| session_guard.py | Private session identity reset |
| docs/INSTALLATION.md | Guest and fresh Supabase installation instructions |

## Run locally

v1.0 includes an exact dependency lock for Python 3.12/Linux, credential-free guest mode and a fresh-install schema. GitHub CI also verifies Python 3.14 compatibility, including the Streamlit hosting environment. Follow the [installation guide](docs/INSTALLATION.md) for local setup or an optional new Supabase workspace.

    python -m pip install -r requirements-lock.txt
    python -m streamlit run app.py

Never commit credentials or confidential data; never apply the fresh schema to an existing database. See the [v1.0 release checklist](docs/V1_RELEASE_CHECKLIST.md).

## Automated checks

Run the full regression suite (including headless Streamlit interface tests):

    python -m unittest discover -v

The v0.9 baseline of 148 checks comprises 16 assignment, 18 reporting, 27 artwork engine, 5 mocked artwork interface/storage, 33 deadline engine, 13 mocked deadline UI/scope, 21 assistant engine and 15 mocked assistant interface/scope tests. They use fictional inputs, including capacity limits, deadline conflicts, empty reports, inclusive dates, attention deduplication and CSV formula-injection protection. They do not measure model prediction accuracy or production usage.

The v0.7 live verification exercised a two-revision proof, feedback, approval and delivery workflow in guest and authenticated modes. Seven confirmed artwork events were verified in the database for one fictional authenticated task. Transactional database checks with two authenticated identity contexts verified isolation, invalid transitions, anonymous denial and append-only grants; test fixtures in that transaction were rolled back. Live regression checks covered manual tasks, sample and CSV imports, classification, assignment, filters, reporting and downloads. These are functional checks, not adoption or production-load metrics.

The v0.8 live verification on 13 December 2026 loaded 15 fictional tasks (5 completed, 10 open); the default alert window showed 2 Critical and 2 High alerts. Changing the lookahead and severity filter worked. A fictional guest proof submission produced a review alert. The existing authenticated workspace loaded its stored records and delivered artwork history without exposing guest records. The owner confirmed the account test. Automated scope tests passed; a fresh two-account live RLS test was not repeated for v0.8. No database migration or changes to existing RLS policies were required.

The v0.9 live verification on 13 December 2026 exercised all five assistant modes with 15 fictional guest tasks (5 completed, 10 open). Summary and alert counts matched prior modules, workload threshold changes worked, and request planning and unassigned-task review produced recommendations without saving records. The authenticated workspace displayed only its stored tasks and existing artwork history rather than guest data. Unapproved creation and assignment were blocked through the existing controls; the guest dataset remained at 15 tasks. Automated isolation tests passed. A fresh two-account live RLS test was not repeated, and database configuration was unchanged.

The v1.0 verification on 13 December 2026 passed all 159 Python regression tests, including headless interface and workspace-session checks. GitHub Actions passed the Python 3.12, Python 3.14 and disposable PostgreSQL RLS jobs on main. Production RLS was enabled on tasks and artwork events; a two-account SQL read-isolation check passed. The deployed application loaded the 15 fictional demo records, classified a sample social-media request, blocked unapproved creation and assignment, and created one temporary task only after approval. A signed-in workspace successfully retrieved its existing stored records after redeployment. Production write-isolation enforcement was tested in disposable CI, not by modifying production records. These are verification results, not evidence of user adoption or independent security certification. [CI evidence](https://github.com/kkvysakhh/open-creative-workflow-ai/actions/runs/49090539807).

## Security, privacy and human oversight

- The public demonstration contains fictional data only. Do not enter confidential business or personal information in guest mode.
- Authenticated task reads and writes use the current user's workspace and Supabase row-level security. Authentication and storage configuration are not changed by the reporting engine.
- The local classifier recommends a category and professional role; the user reviews and approves the actual record. The assignment engine does not automatically select or save a candidate.
- Reports are generated on demand from the current workspace, are read-only and are not automatically sent or scheduled. Downloaded reports can contain private task details and should be handled accordingly.
- Artwork event storage uses account-specific RLS, ownership checks, server-generated timestamps, validated transitions and append-only grants for authenticated users. A unique sequence rejects duplicate concurrent submissions. Deleting a parent task also removes its artwork history.
- Deadline alerts are calculated from the current authorized task snapshot. Artwork queries are restricted to the authenticated owner and visible task IDs, with validated history and a task-status fallback if unavailable. Guest history remains session-only. No alerts automatically change tasks, assign work, send messages or approve artwork.
- The v0.9 assistant uses the current authorized task snapshot and existing scoped artwork adapter. Its widget keys are account-specific (or guest-session epoch-specific); it has no write callbacks and does not store or send assistant answers externally.
- No real company or employee dataset, credentials, or proprietary artwork is included.

## Current limitations

- This is an early-stage project, not a production staffing or monitoring system. The small synthetic classifier dataset is not a validated accuracy benchmark.
- Assignment capacity is measured in active task counts, not estimated work hours. Team profiles are session-only and recommendations need human verification.
- A report date window filters existing task deadlines. It does not reconstruct historical task creation, status changes or completion events. The completion rate measures current statuses in the selected records.
- Artwork proof and delivery references are text metadata only, not file uploads. Approval is by the signed-in workspace owner, not an independent multi-user reviewer; no automated notifications or third-party integrations are provided.
- Deadline alerts are current, deterministic signals, not predicted completion dates, background monitoring, scheduled reminders or delivery guarantees. Workload warnings count near-deadline tasks, not hours.
- The v0.9 assistant supports predefined workflow questions rather than arbitrary conversational AI; request and assignment plans must be reviewed and entered through the original human-approved workflows. No paid inference API is required.
- CSV and text exports are available; visual file exports, historical analytics, permanent team profiles and automated delivery are future improvements.

## Development roadmap

- v0.1 — Foundation, task tracker and public demo.
- v0.2 — Workflow analytics, sample dataset, filters and CSV reporting.
- v0.3 — Supabase authentication, permanent storage and user isolation.
- [v0.4.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.4.0) — Local task classification with human approval.
- [v0.5.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.5.0) — Intelligent task assignment with human approval and reproducible tests.
- [v0.6.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.6.0) — Automated workflow snapshot reporting and safe exports.
- [v0.7.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.7.0) — Artwork revisions, human proof approval, delivery reference tracking and secure persistent artwork history.
- [v0.8.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.8.0) — Intelligent deadline management and workflow alerts.
- [v0.9.0](https://github.com/kkvysakhh/open-creative-workflow-ai/releases/tag/v0.9.0) — AI-Powered Workflow Assistant: unified local analysis and read-only recommendations.
- v1.0.0 — Reproducible open-source foundation: exact dependency lock, fresh-install schema and guide, Python 3.12/3.14 and PostgreSQL CI, improved onboarding, guest/authenticated checks and two-identity production read-isolation verification. No production database migration.
- Future — Historical status analytics, persistent team configuration, visual exports, and accessibility improvements.

## Contributing

Feedback, bug reports, documentation improvements and small feature proposals are welcome. Open an issue describing the problem, expected behavior and reproducible steps; use fictional data in any example. For code changes, create a branch, run the tests, and open a pull request describing the change and its limitations. Please do not publish real credentials, business records or employee information.

## License

MIT — see [LICENSE](LICENSE). The project retains its original vision of accessible, explainable and privacy-conscious creative workflow automation.
