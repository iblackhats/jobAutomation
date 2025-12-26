import os
import re
import sqlite3
from collections import Counter
from datetime import datetime
from typing import List, Optional

import pandas as pd
import plotly.express as px
import streamlit as st

from job_search_automation import JobSearchAutomation

DB_PATH = os.getenv("DATABASE_PATH", "job_search.db")

STOPWORDS = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "below",
    "between",
    "both",
    "but",
    "by",
    "can",
    "did",
    "do",
    "does",
    "doing",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "further",
    "had",
    "has",
    "have",
    "having",
    "he",
    "her",
    "here",
    "hers",
    "herself",
    "him",
    "himself",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "itself",
    "just",
    "me",
    "more",
    "most",
    "my",
    "myself",
    "no",
    "nor",
    "not",
    "now",
    "of",
    "off",
    "on",
    "once",
    "only",
    "or",
    "other",
    "our",
    "ours",
    "ourselves",
    "out",
    "over",
    "own",
    "same",
    "she",
    "should",
    "so",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "theirs",
    "them",
    "themselves",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "to",
    "too",
    "under",
    "until",
    "up",
    "very",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "whom",
    "why",
    "with",
    "you",
    "your",
    "yours",
    "yourself",
    "yourselves",
}


def get_db_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            location TEXT,
            salary TEXT,
            description TEXT,
            url TEXT UNIQUE,
            source TEXT,
            posted_date TEXT,
            applied_date TEXT,
            status TEXT DEFAULT 'new',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            job_id INTEGER,
            application_date TEXT,
            method TEXT,
            notes TEXT,
            FOREIGN KEY (job_id) REFERENCES jobs (id)
        )
        """
    )

    conn.commit()
    conn.close()


def load_jobs(status_filter=None, source_filter=None, search_query=None, limit=500):
    conn = get_db_connection()

    where = []
    params = []

    if status_filter and status_filter != "All":
        where.append("status = ?")
        params.append(status_filter)

    if source_filter and source_filter != "All":
        where.append("source = ?")
        params.append(source_filter)

    if search_query:
        where.append("(title LIKE ? OR company LIKE ? OR location LIKE ?)")
        q = f"%{search_query}%"
        params.extend([q, q, q])

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    query = f"""
        SELECT
            id, title, company, location, salary, description, url, source,
            posted_date, applied_date, status, created_at
        FROM jobs
        {where_sql}
        ORDER BY datetime(created_at) DESC
        LIMIT ?
    """
    params.append(limit)

    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    return df


def update_job_status(job_id: int, new_status: str, applied_date: Optional[str] = None):
    conn = get_db_connection()
    cur = conn.cursor()

    if applied_date:
        cur.execute(
            "UPDATE jobs SET status = ?, applied_date = ? WHERE id = ?",
            (new_status, applied_date, job_id),
        )
    else:
        cur.execute(
            "UPDATE jobs SET status = ? WHERE id = ?",
            (new_status, job_id),
        )

    conn.commit()
    conn.close()


def delete_job(job_id: int):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    conn.commit()
    conn.close()


def get_summary_counts():
    conn = get_db_connection()
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) FROM jobs")
    total = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM jobs WHERE status = 'new'")
    new_count = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM jobs WHERE status = 'applied'")
    applied = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM jobs WHERE status = 'ignored'")
    ignored = cur.fetchone()[0]

    conn.close()
    return {
        "total": total,
        "new": new_count,
        "applied": applied,
        "ignored": ignored,
    }


def run_job_search(
    keywords: str,
    locations: str,
    max_results: int,
    enable_indeed: bool,
    enable_remoteok: bool,
    enable_arbeitnow: bool,
    enable_linkedin: bool,
):
    """
    Runs a scrape and stores results into DB using your existing JobSearchAutomation.
    Notes:
    - LinkedIn scraping depends on Selenium/Chrome. On Streamlit Cloud this typically fails.
      So enable_linkedin is off by default in the UI.
    """
    automation = JobSearchAutomation()

    all_jobs = []
    per_source = {
        "Indeed": 0,
        "RemoteOK": 0,
        "Arbeitnow": 0,
        "LinkedIn": 0,
    }

    if enable_indeed:
        indeed_jobs = automation.search_indeed(keywords=keywords, location=locations, max_results=max_results)
        per_source["Indeed"] = len(indeed_jobs)
        all_jobs.extend(indeed_jobs)

    if enable_remoteok:
        remoteok_jobs = automation.search_remoteok(keywords=keywords, location=locations, max_results=max_results)
        per_source["RemoteOK"] = len(remoteok_jobs)
        all_jobs.extend(remoteok_jobs)

    if enable_arbeitnow:
        arbeitnow_jobs = automation.search_arbeitnow(keywords=keywords, location=locations, max_results=max_results)
        per_source["Arbeitnow"] = len(arbeitnow_jobs)
        all_jobs.extend(arbeitnow_jobs)

    if enable_linkedin:
        linkedin_jobs = automation.search_linkedin(keywords=keywords, location=locations, max_results=max_results)
        per_source["LinkedIn"] = len(linkedin_jobs)
        all_jobs.extend(linkedin_jobs)

    new_jobs = automation.save_jobs(all_jobs)
    automation.cleanup()
    return {
        "found_total": len(all_jobs),
        "saved_new": new_jobs,
        "per_source": per_source,
    }


def extract_resume_text(uploaded_file) -> str:
    if uploaded_file is None:
        return ""

    name = (uploaded_file.name or "").lower()
    if name.endswith(".txt"):
        try:
            uploaded_file.seek(0)
        except Exception:
            pass
        data = uploaded_file.read()
        try:
            return data.decode("utf-8", errors="ignore")
        except Exception:
            return str(data)

    if name.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except Exception as e:
            raise RuntimeError(
                "PDF parsing requires pypdf. Add it to requirements.txt and reinstall dependencies."
            ) from e

        try:
            uploaded_file.seek(0)
        except Exception:
            pass
        reader = PdfReader(uploaded_file)
        parts = []
        for page in reader.pages:
            try:
                parts.append(page.extract_text() or "")
            except Exception:
                parts.append("")
        return "\n".join(parts)

    if name.endswith(".docx"):
        try:
            import docx2txt
        except Exception as e:
            raise RuntimeError(
                "DOCX parsing requires docx2txt. Add it to requirements.txt and reinstall dependencies."
            ) from e

        try:
            uploaded_file.seek(0)
        except Exception:
            pass

        tmp_path = os.path.join(os.getcwd(), f"_resume_{datetime.now().timestamp()}_{uploaded_file.name}")
        with open(tmp_path, "wb") as f:
            f.write(uploaded_file.getbuffer())
        try:
            return docx2txt.process(tmp_path) or ""
        finally:
            try:
                os.remove(tmp_path)
            except Exception:
                pass

    raise RuntimeError("Unsupported resume format. Upload a PDF, DOCX, or TXT file.")


def tokenize(text: str) -> List[str]:
    if not text:
        return []
    text = text.lower()
    text = re.sub(r"[^a-z0-9+.#-]+", " ", text)
    tokens = [t.strip() for t in text.split() if t.strip()]
    tokens = [t for t in tokens if len(t) >= 2 and t not in STOPWORDS]
    return tokens


def extract_keywords(text: str, top_n: int = 40) -> List[str]:
    tokens = tokenize(text)
    if not tokens:
        return []
    counts = Counter(tokens)
    common = [w for w, _ in counts.most_common(top_n)]
    return common


def compute_match_score(job_text: str, resume_terms: List[str]) -> int:
    if not resume_terms:
        return 0
    tokens = tokenize(job_text)
    if not tokens:
        return 0

    token_counts = Counter(tokens)
    score = 0
    for term in resume_terms:
        if not term:
            continue
        if term in token_counts:
            score += min(5, token_counts[term])
    return int(score)


def main():
    st.set_page_config(
        page_title="Job Search Automation",
        page_icon="🔎",
        layout="wide",
    )

    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.25rem; padding-bottom: 2.5rem; }
        [data-testid="stMetricValue"] { font-size: 1.5rem; }
        [data-testid="stMetricLabel"] { font-size: 0.9rem; opacity: 0.85; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    ensure_schema()

    st.title("Job Search Automation Dashboard")

    # Sidebar: settings
    with st.sidebar:
        st.header("Search Settings")

        default_keywords = os.getenv("KEYWORDS", "software engineer,developer,programmer")
        default_locations = os.getenv("LOCATIONS", "Remote")
        default_max = int(os.getenv("MAX_RESULTS_PER_SITE", "50"))

        keywords = st.text_input("Keywords (comma-separated)", value=default_keywords)
        locations = st.text_input("Locations (comma-separated)", value=default_locations)
        max_results = st.number_input("Max results per site", min_value=1, max_value=200, value=default_max)

        st.divider()
        st.header("Scrapers")
        enable_indeed = st.checkbox("Indeed", value=True)
        enable_remoteok = st.checkbox("RemoteOK (JSON)", value=True)
        enable_arbeitnow = st.checkbox("Arbeitnow (API)", value=True)
        enable_linkedin = st.checkbox(
            "LinkedIn (Selenium)",
            value=False,
            help="Often fails on Streamlit Cloud because Chrome/driver isn't available.",
        )

        st.divider()
        st.header("Actions")

        run_search = st.button("Run job search now", type="primary")
        refresh = st.button("Refresh dashboard")

        st.divider()
        st.header("Profile / Resume Matching")
        about_me = st.text_area(
            "About me (paste a paragraph)",
            value="",
            help="Example: your education, experience, preferred roles, tech stack, location, and what you're looking for.",
        )
        resume_file = st.file_uploader(
            "Upload resume (PDF/DOCX/TXT)",
            type=["pdf", "docx", "txt"],
            accept_multiple_files=False,
        )
        enable_resume_match = st.checkbox("Enable profile-based ranking", value=bool(resume_file) or bool(about_me.strip()))
        resume_top_n = st.slider("Resume keywords (top N)", min_value=10, max_value=80, value=40, step=5)

        resume_text = ""
        resume_terms: List[str] = []
        if resume_file is not None:
            try:
                resume_text = extract_resume_text(resume_file)
                resume_terms = extract_keywords(resume_text, top_n=int(resume_top_n))
            except Exception as e:
                st.error(str(e))
                resume_terms = []

        about_terms: List[str] = []
        if about_me.strip():
            about_terms = extract_keywords(about_me, top_n=min(30, int(resume_top_n)))

        profile_terms = list(dict.fromkeys(about_terms + resume_terms))

        manual_terms = st.text_area(
            "Extra keywords (comma-separated)",
            value="",
            help="Add/override keywords for matching (e.g., react, fastapi, aws).",
        )
        if manual_terms.strip():
            profile_terms = list(
                dict.fromkeys(profile_terms + [t.strip().lower() for t in manual_terms.split(",") if t.strip()])
            )

        st.caption(f"Profile keywords loaded: {len(profile_terms)}")
        augment_search = st.checkbox(
            "Augment search keywords using profile",
            value=False,
            help="Adds your profile keywords to the scraper search query (can improve recall, but may add noise).",
        )

    # Top metrics
    counts = get_summary_counts()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total jobs", counts["total"])
    c2.metric("New", counts["new"])
    c3.metric("Applied", counts["applied"])
    c4.metric("Ignored", counts["ignored"])

    tab_jobs, tab_analytics = st.tabs(["Jobs", "Analytics"])

    with tab_jobs:
        if run_search:
            with st.spinner("Searching and saving jobs..."):
                try:
                    effective_keywords = keywords
                    if augment_search and profile_terms:
                        effective_keywords = ",".join(
                            list(dict.fromkeys([k.strip() for k in keywords.split(",") if k.strip()] + profile_terms[:12]))
                        )

                    result = run_job_search(
                        keywords=effective_keywords,
                        locations=locations,
                        max_results=int(max_results),
                        enable_indeed=enable_indeed,
                        enable_remoteok=enable_remoteok,
                        enable_arbeitnow=enable_arbeitnow,
                        enable_linkedin=enable_linkedin,
                    )

                    per_source = result.get("per_source", {})
                    st.success(
                        f"Done. Found {result['found_total']} jobs; saved {result['saved_new']} new."
                    )
                    st.info(
                        " | ".join([f"{k}: {v}" for k, v in per_source.items() if v is not None])
                    )
                except Exception as e:
                    st.error(f"Search failed: {e}")

        if refresh:
            st.rerun()

        st.divider()

        # Filters
        st.subheader("Jobs")

        f1, f2, f3, f4, f5 = st.columns([1, 1, 2, 1, 1])
        with f1:
            status_filter = st.selectbox("Status", ["All", "new", "applied", "ignored"])
        with f2:
            conn = get_db_connection()
            sources = pd.read_sql_query(
                "SELECT DISTINCT source FROM jobs WHERE source IS NOT NULL AND source != ''",
                conn,
            )
            conn.close()
            source_values = ["All"] + sorted([s for s in sources["source"].dropna().tolist() if s])
            source_filter = st.selectbox("Source", source_values)
        with f3:
            search_query = st.text_input("Search title/company/location", value="")
        with f4:
            limit = st.number_input("Max rows", min_value=50, max_value=2000, value=500, step=50)
        with f5:
            sort_mode = st.selectbox("Sort", ["Newest", "Resume Match"], index=0)

        min_match = 0
        if enable_resume_match and profile_terms:
            min_match = st.slider("Minimum resume match", min_value=0, max_value=20, value=1, step=1)

        df = load_jobs(
            status_filter=status_filter,
            source_filter=source_filter,
            search_query=search_query.strip() if search_query else None,
            limit=int(limit),
        )

        if enable_resume_match and profile_terms and not df.empty:
            def _job_text(row) -> str:
                return " ".join(
                    [
                        str(row.get("title") or ""),
                        str(row.get("company") or ""),
                        str(row.get("location") or ""),
                        str(row.get("description") or ""),
                    ]
                )

            df["match_score"] = df.apply(lambda r: compute_match_score(_job_text(r), profile_terms), axis=1)
            if min_match > 0:
                df = df[df["match_score"] >= int(min_match)].copy()

            if sort_mode == "Resume Match":
                df = df.sort_values(["match_score", "created_at"], ascending=[False, False])

        if df.empty:
            st.info("No jobs found for the selected filters.")
            return

        display_df = df.copy()
        if "url" in display_df.columns:
            display_df["url"] = display_df["url"].fillna("")

        column_order = [
            c
            for c in [
                "match_score",
                "title",
                "company",
                "location",
                "salary",
                "source",
                "status",
                "posted_date",
                "created_at",
                "url",
            ]
            if c in display_df.columns
        ]
        display_df = display_df[column_order]

        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "url": st.column_config.LinkColumn("url"),
                "match_score": st.column_config.NumberColumn("match_score", help="Overlap between resume keywords and job text"),
            },
        )

        st.divider()

        # Row actions
        st.subheader("Update / Manage a job")

        job_ids = df["id"].tolist()
        selected_id = st.selectbox("Select job id", job_ids)

        selected_row = df[df["id"] == selected_id].iloc[0].to_dict()

        st.write(
            {
                "title": selected_row.get("title"),
                "company": selected_row.get("company"),
                "location": selected_row.get("location"),
                "source": selected_row.get("source"),
                "status": selected_row.get("status"),
                "match_score": selected_row.get("match_score") if "match_score" in selected_row else None,
                "url": selected_row.get("url"),
            }
        )

        a1, a2, a3, a4 = st.columns([1, 1, 1, 1])

        with a1:
            if st.button("Mark Applied"):
                update_job_status(
                    job_id=int(selected_id),
                    new_status="applied",
                    applied_date=datetime.now().strftime("%Y-%m-%d"),
                )
                st.success("Marked as applied.")
                st.rerun()

        with a2:
            if st.button("Mark Ignored"):
                update_job_status(job_id=int(selected_id), new_status="ignored")
                st.success("Marked as ignored.")
                st.rerun()

        with a3:
            if st.button("Mark New"):
                update_job_status(job_id=int(selected_id), new_status="new")
                st.success("Marked as new.")
                st.rerun()

        with a4:
            if st.button("Delete Job", type="secondary"):
                delete_job(int(selected_id))
                st.warning("Deleted job.")
                st.rerun()

        st.divider()

        # Export
        st.subheader("Export")
        csv_bytes = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="Download CSV",
            data=csv_bytes,
            file_name="jobs.csv",
            mime="text/csv",
        )

    with tab_analytics:
        st.subheader("Analytics")
        df_all = load_jobs(limit=2000)
        if df_all.empty:
            st.info("No jobs yet. Run a search first.")
        else:
            a1, a2 = st.columns(2)
            with a1:
                by_status = df_all.groupby("status").size().reset_index(name="count")
                fig = px.bar(by_status, x="status", y="count", title="Jobs by status")
                st.plotly_chart(fig, use_container_width=True)
            with a2:
                by_source = df_all.groupby("source").size().reset_index(name="count")
                fig = px.pie(by_source, names="source", values="count", title="Jobs by source")
                st.plotly_chart(fig, use_container_width=True)

            by_location = (
                df_all.assign(location=df_all["location"].fillna(""))
                .assign(location=lambda d: d["location"].where(d["location"].str.len() > 0, "Unknown"))
                .groupby("location")
                .size()
                .reset_index(name="count")
                .sort_values("count", ascending=False)
                .head(15)
            )
            fig = px.bar(by_location, x="count", y="location", orientation="h", title="Top locations")
            st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    main()