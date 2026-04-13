import os
from dotenv import load_dotenv
from inkbox import Inkbox


load_dotenv()

with Inkbox(api_key=os.getenv("INKBOX_API_KEY")) as inkbox:
    identity = inkbox.get_identity("my-agent1")
    identity.send_email(
        to=["pradyumna.nunna@gmail.com"],
        subject="Hello from my agent",
        body_text="It works!",
    )