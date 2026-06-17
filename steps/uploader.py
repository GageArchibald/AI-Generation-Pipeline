"""
steps/uploader.py
Uploads video to YouTube using the official YouTube Data API v3.
Also has a stub for TikTok (requires unofficial approach).

YouTube setup (one-time):
1. Go to console.cloud.google.com
2. Create a project → Enable "YouTube Data API v3"
3. Create OAuth 2.0 credentials (Desktop app)
4. Download as client_secrets.json and place in project root
5. First run will open a browser for auth — credentials cached after that
"""

import logging
import pickle
from pathlib import Path

log = logging.getLogger(__name__)

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
TOKEN_FILE = "youtube_token.pickle"


class VideoUploader:
    def __init__(self, cfg):
        self.cfg = cfg

    def upload(self, video_path: Path, title: str, description: str, tags: list[str]) -> str:
        if self.cfg.upload_to_youtube:
            url = self._upload_youtube(video_path, title, description, tags)
            return url
        return "upload disabled"

    def _upload_youtube(self, video_path: Path, title: str, description: str, tags: list[str]) -> str:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        import google.auth.transport.requests

        creds = self._get_credentials()
        youtube = build("youtube", "v3", credentials=creds)

        body = {
            "snippet": {
                "title": title[:100],
                "description": description,
                "tags": tags[:500],  # YouTube tag limit
                "categoryId": self.cfg.youtube_category,
            },
            "status": {
                "privacyStatus": self.cfg.youtube_privacy,
                "selfDeclaredMadeForKids": False,
            },
        }

        media = MediaFileUpload(
            str(video_path),
            mimetype="video/mp4",
            resumable=True,
            chunksize=1024 * 1024 * 5,  # 5MB chunks
        )

        request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

        log.info("  Uploading to YouTube (resumable)...")
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                pct = int(status.progress() * 100)
                log.info(f"  Upload progress: {pct}%")

        video_id = response["id"]
        url = f"https://youtube.com/shorts/{video_id}"
        log.info(f"  YouTube upload complete: {url}")
        return url

    def _get_credentials(self):
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        import google.auth.transport.requests

        creds = None
        token_path = Path(TOKEN_FILE)

        if token_path.exists():
            with open(token_path, "rb") as f:
                creds = pickle.load(f)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(google.auth.transport.requests.Request())
            else:
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.cfg.youtube_client_secrets, SCOPES
                )
                creds = flow.run_local_server(port=0)
            with open(token_path, "wb") as f:
                pickle.dump(creds, f)

        return creds
