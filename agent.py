import os
import json
import requests
from dotenv import load_dotenv
from inkbox import Inkbox
from groq import Groq
import time

load_dotenv()

SEEN_JOBS_FILE = "seen_jobs.json"
groq_client = Groq(api_key=os.getenv("GROQ_API_KEY"))

def load_seen_jobs():
    if os.path.exists(SEEN_JOBS_FILE):
        with open(SEEN_JOBS_FILE, "r") as f:
            return set(json.load(f))
    return set()

def save_seen_jobs(seen_jobs):
    with open(SEEN_JOBS_FILE, "w") as f:
        json.dump(list(seen_jobs), f)

def get_new_jobs(jobs):
    seen = load_seen_jobs()
    new_jobs = [job for job in jobs if job["job_id"] not in seen]
    seen.update(job["job_id"] for job in new_jobs)
    save_seen_jobs(seen)
    return new_jobs

def fetch_frontend_jobs():
    url = "https://jsearch.p.rapidapi.com/search"
    headers = {
        "X-RapidAPI-Key": os.getenv("RAPID_API_KEY"),
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com"
    }
    params = {
        "query": "React frontend engineer",
        "page": "1",
        "num_pages": "3",
        "country": "us"
    }
    response = requests.get(url, headers=headers, params=params)
    return response.json().get("data", [])

def format_jobs_email_html(jobs):
    html = "<h2>🚀 Daily Frontend Job Digest</h2>"
    for i, job in enumerate(jobs, 1):
        html += f"""
        <div>
            <h3>{i}. {job['job_title']} at {job['employer_name']}</h3>
            <p>📍 {job.get('job_city', 'Remote')}, {job.get('job_state', '')}</p>
            <p><a href="{job.get('job_apply_link', '#')}">Apply Here</a></p>
            <hr/>
        </div>
        """
    return html

def send_job_digest(jobs):
    with Inkbox(api_key=os.getenv("INKBOX_API_KEY")) as inkbox:
        identity = inkbox.get_identity("myagent")
        identity.send_email(
            to=["pradyumna.nunna@gmail.com"],
            subject="Daily Frontend Job Digest",
            body_html=format_jobs_email_html(jobs)
        )
        print("Digest sent!")

def ai_decide_reply(email_subject, email_body):
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{
            "role": "user",
            "content": f"""You are a job seeking assistant for Pradyumna, a frontend engineer with 3 years of experience at TCS and a Masters from Northeastern University in Boston.

You received this email:
Subject: {email_subject}
Body: {email_body}

Write a short, professional, personalized reply. If it's an interview request, confirm availability. If it's a rejection, reply graciously. If it's a job opportunity, express interest."""
        }]
    )
    return response.choices[0].message.content

def run_agent():
    with Inkbox(api_key=os.getenv("INKBOX_API_KEY")) as inkbox:
        identity = inkbox.get_identity("myagent")

        # Step 1: Fetch jobs and send digest for new ones only
        print("Fetching jobs...")
        jobs = fetch_frontend_jobs()
        new_jobs = get_new_jobs(jobs)

        if new_jobs:
            print(f"Found {len(new_jobs)} new jobs, sending digest...")
            send_job_digest(new_jobs)
        else:
            print("No new jobs found, skipping digest.")

        # Step 2: Listen for recruiter emails and AI reply
        print("Listening for recruiter emails...")
        for email in identity.iter_unread_emails():
            if email.from_address == "risencloud904@inkboxmail.com":
                continue

            print(f"New email from: {email.from_address}")
            
            # Get full thread for context
            thread = identity.get_thread(email.thread_id)
            body = thread.messages[-1].snippet if thread.messages else email.snippet or ""
            
            reply = ai_decide_reply(email.subject, body)
            
            identity.send_email(
                to=[email.from_address],
                subject=f"Re: {email.subject}",
                body_text=reply,
                in_reply_to_message_id=email.message_id
            )
            identity.mark_emails_read([email.id])
            print(f"AI replied to {email.from_address}")

if __name__ == "__main__":
    if __name__ == "__main__":
        print("Agent started!")
    while True:
        run_agent()
        print("Waiting 60 seconds...")
        time.sleep(60)