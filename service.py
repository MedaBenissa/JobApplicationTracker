from datetime import date
import sqlite3


class JobService:
    stages = ("Applied", "Interview", "Offer", "Rejected", "Withdrawn", "Accepted")

    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL, role TEXT NOT NULL,
                applied TEXT NOT NULL, stage TEXT NOT NULL,
                interviewed INTEGER NOT NULL, notes TEXT NOT NULL
            )
        """)

    def save(self, data, job_id=None):
        def field(name, limit, required=True):
            value = data.get(name, "")
            if not isinstance(value, str) or len(value.strip()) > limit:
                raise ValueError(f"Invalid {name} (maximum {limit} characters).")
            if required and not value.strip():
                raise ValueError(f"Enter {name}.")
            return value.strip()

        company = field("company", 120)
        role = field("role", 150)
        applied = field("applied", 10)
        try:
            day = date.fromisoformat(applied)
        except ValueError:
            raise ValueError("Enter a valid application date.") from None
        if applied != day.isoformat() or day > date.today():
            raise ValueError("Use YYYY-MM-DD, today or earlier.")
        stage = field("stage", 20)
        if stage not in self.stages:
            raise ValueError("Choose a valid stage.")
        previous = None
        if job_id is not None:
            previous = self.db.execute("SELECT interviewed FROM jobs WHERE id=?", (job_id,)).fetchone()
            if previous is None:
                raise LookupError
        reached = data.get("interviewed", bool(previous and previous[0]))
        if type(reached) is not bool:
            raise ValueError("Invalid interview flag.")
        values = (company, role, applied, stage, reached or stage == "Interview", field("notes", 4000, False))
        with self.db:
            if job_id is None:
                return self.db.execute("""
                    INSERT INTO jobs(company,role,applied,stage,interviewed,notes)
                    VALUES(?,?,?,?,?,?)
                """, values).lastrowid
            self.db.execute("""
                UPDATE jobs SET company=?,role=?,applied=?,stage=?,interviewed=?,notes=?
                WHERE id=?
            """, (*values, job_id))
            return job_id

    def delete(self, job_id):
        with self.db:
            if not self.db.execute("DELETE FROM jobs WHERE id=?", (job_id,)).rowcount:
                raise LookupError

    def dashboard(self):
        jobs = [dict(row) for row in self.db.execute("SELECT * FROM jobs ORDER BY applied DESC,id DESC")]
        total = len(jobs)
        interviews = sum(job["interviewed"] for job in jobs)
        return dict(jobs=jobs, stages=self.stages, today=date.today().isoformat(),
                    total=total, interviews=interviews,
                    offers=sum(job["stage"] in ("Offer", "Accepted") for job in jobs),
                    rate=round(100 * interviews / total, 1) if total else None)
