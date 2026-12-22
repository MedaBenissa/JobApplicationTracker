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

        columns = {row["name"] for row in self.db.execute("PRAGMA table_info(jobs)")}
        with self.db:
            for column in ("cv_version", "source"):
                if column not in columns:
                    self.db.execute(f"ALTER TABLE jobs ADD COLUMN {column} TEXT NOT NULL DEFAULT ''")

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
            previous = self.db.execute("SELECT interviewed, cv_version, source FROM jobs WHERE id=?", (job_id,)).fetchone()
            if previous is None:
                raise LookupError
        reached = data.get("interviewed", bool(previous and previous[0]))
        if type(reached) is not bool:
            raise ValueError("Invalid interview flag.")
        def label(key):
            if previous and key not in data:
                return previous[key]
            return " ".join(field(key, 80, False).split())

        values = (company, role, applied, stage, reached or stage == "Interview", field("notes", 4000, False),
                  label("cv_version"), label("source"))
        with self.db:
            if job_id is None:
                return self.db.execute("""
                    INSERT INTO jobs(company,role,applied,stage,interviewed,notes,cv_version,source)
                    VALUES(?,?,?,?,?,?,?,?)
                """, values).lastrowid
            self.db.execute("""
                UPDATE jobs SET company=?,role=?,applied=?,stage=?,interviewed=?,notes=?,cv_version=?,source=?
                WHERE id=?
            """, (*values, job_id))
            return job_id

    def delete(self, job_id):
        with self.db:
            if not self.db.execute("DELETE FROM jobs WHERE id=?", (job_id,)).rowcount:
                raise LookupError

    @staticmethod
    def breakdown(jobs, key):
        groups = {}
        for job in jobs:
            name = job[key]
            group = groups.setdefault(name.casefold(), dict(name=name, total=0, interviews=0))
            group["total"] += 1
            group["interviews"] += job["interviewed"]
        for group in groups.values():
            group["rate"] = round(100 * group["interviews"] / group["total"], 1)
        return sorted(groups.values(), key=lambda g: (
            not g["name"], -g["interviews"] / g["total"], -g["total"], g["name"].casefold()
        ))

    def dashboard(self):
        jobs = [dict(row) for row in self.db.execute("SELECT * FROM jobs ORDER BY applied DESC,id DESC")]
        total = len(jobs)
        interviews = sum(job["interviewed"] for job in jobs)
        return dict(cv_versions=self.breakdown(jobs, "cv_version"),
                    sources=self.breakdown(jobs, "source"),
                    jobs=jobs, stages=self.stages, today=date.today().isoformat(),
                    total=total, interviews=interviews,
                    offers=sum(job["stage"] in ("Offer", "Accepted") for job in jobs),
                    rate=round(100 * interviews / total, 1) if total else None)
