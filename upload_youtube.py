
import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def main():
    client_id = os.environ["YOUTUBE_CLIENT_ID"]
    client_secret = os.environ["YOUTUBE_CLIENT_SECRET"]
    refresh_token = os.environ["YOUTUBE_REFRESH_TOKEN"]

    credentials = Credentials(
        None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=SCOPES
    )

    credentials.refresh(Request())
    youtube = build("youtube", "v3", credentials=credentials)

    metadata = Path("output/metadata.txt").read_text(
        encoding="utf-8"
    ).splitlines()

    title = metadata[0][:100]
    description = "\n".join(metadata[1:])[:5000]

    body = {
        "snippet": {
            "title": title,
            "description": description,
            "categoryId": "27",
            "tags": ["shorts", "facts", "science"]
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=MediaFileUpload(
            "output/short.mp4",
            mimetype="video/mp4",
            resumable=True
        )
    )

    result = request.execute()
    print("Video uploaded:", result["id"])

if __name__ == "__main__":
    main()
