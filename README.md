# Shortlist

A local application tracker for one person. Requires Python 3.12. No package installation or database setup.

## Run

Open PowerShell in this folder and run `python app.py`. Visit http://127.0.0.1:8765 and keep the terminal open. Stop with Ctrl+C. Use the exact address because writes check the browser origin.

## Track an application

1. Add company, role, application date and optional notes. Enter each submission once. Multiple roles at the same employer are separate submissions.
2. Edit the stage when you get an interview invitation. Interview checks the interview box automatically. Keep it checked when changing to Rejected, Offer, Accepted or Withdrawn. For older applications check it manually if you reached an interview. An offer alone does not imply an interview.
3. To correct a mistake, choose a stage other than Interview and clear the box. Delete removes a record permanently. Use Withdrawn to retain it in the denominator.

Conversion is 100 × applications that reached interview / all saved applications, rounded to one decimal. Three interviews across ten applications give 30% even if one ended in rejection. Multiple rounds count once. An empty list shows a dash. Recent pending submissions can lower the rate. Search and filters affect only the list. Offers counts current Offer and Accepted records.

## Design and operations

The browser sends JSON to app.py. GET and POST use /jobs. PUT and DELETE use /jobs/{id}. JobService in service.py owns validation, SQLite queries and metrics. The interview flag retains the milestone without requiring a stage history. This means time to interview and individual rounds are unavailable.

Each write returns a full dashboard. This keeps the browser simple for personal volumes. Use one tab to avoid overwriting edits. The standard library server binds to loopback and has no authentication. Keep it local. Data lives in jobs.sqlite3 beside app.py in plain text. Stop the app before copying that file for backup. To restore, stop the app and replace the database with a backup. Git ignores the database.

## Tests and CI

Run python -m unittest discover -v from this folder. Tests use temporary or in-memory databases. To check JavaScript syntax locally, use node --check static/app.js with Node installed. Node is optional for running the tracker.

Use this folder as the repository root. Push to GitHub with .github/workflows/tests.yml included. Every push and pull request runs both checks on Ubuntu. The HTTP test covers static assets and the application lifecycle. Browser interactions still require a manual check.

## Comparing CVs and sources

Use a distinct CV version label for each revision, such as Backend v2. Enter where you found the role under Source. Both fields suggest previous labels and accept custom names. Only the labels are stored. Keep the actual CV files separately.

Reports rank named groups by the share of their applications that reached interview. Equal rates favor larger samples. Missing labels appear last as Unspecified. Capitalization and repeated spaces are ignored when grouping. Search matches both fields and leaves the reports unchanged.

The first startup adds both fields to existing records. Edit older applications to fill them in. A high rate from one submission is weak evidence. Compare similar roles and allow recent applications time to receive responses.
