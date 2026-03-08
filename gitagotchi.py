#!/usr/bin/env python3
"""
GitPet - A virtual pet that shows happiness based on GitHub commit activity
"""

import sys
from datetime import datetime, timezone, timedelta
import requests
from textual.app import App, ComposeResult
from textual.widgets import Static

class GitPet(Static):
    """Widget that displays a face based on commit activity"""

    def __init__(self):
        super().__init__()
        self.commit_count = 0
        self.username = ""
        self.mood = "waiting"

    def update_pet(self, username, commit_count=0):
        """Update pet mood based on commit count in last 72h"""
        self.username = username
        self.commit_count = commit_count
        self.calculate_mood()
        self.refresh()

    def calculate_mood(self):
        """Calculate pet mood based on number of commits in last 72h"""
        if not self.username:
            self.mood = "waiting"
            return

        if self.commit_count is None:  # error state
            self.mood = "sad"
            return

        if self.commit_count == 0:
            self.mood = "sad"
        elif self.commit_count < 3:
            self.mood = "neutral"
        elif self.commit_count < 10:
            self.mood = "happy"
        else:
            self.mood = "super_happy"

    def get_face(self):
        """Return ASCII face based on current mood"""
        faces = {
            "super_happy": r"""
    ┌─────────────────┐
    │                 │
    │     >  w  <     │
    │                 │
    │                 │
    │                 │
    │                 │
    └─────────────────┘""",

            "happy": r"""
    ┌─────────────────┐
    │                 │
    │                 │
    │     ^  u  ^     │
    │                 │
    │                 │
    │                 │
    └─────────────────┘""",

            "neutral": r"""
    ┌─────────────────┐
    │                 │
    │                 │
    │     -  u  -     │
    │                 │
    │                 │
    │                 │
    └─────────────────┘""",

            "sad": r"""
    ┌─────────────────┐
    │                 │
    │                 │
    │                 │
    │                 │
    │                 │
    │     X  _  X     │
    └─────────────────┘""",

            "waiting": r"""
    ┌─────────────────┐
    │                 │
    │                 │
    │     o  u  o     │
    │                 │
    │                 │
    │                 │
    └─────────────────┘"""
        }
        # "tired" and "thinking" removed as per new logic; keep only used moods
        return faces.get(self.mood, faces["waiting"])

    def render(self):
        """Render the pet face"""
        return self.get_face()

class GitPetApp(App):
    """Just the pet - nothing else"""

    CSS = """
    Screen {
        background: $background;
        align: center middle;
    }

    Static {
        width: 40;
        height: 12;
        content-align: center middle;
        color: $text;
    }
    """

    def __init__(self, initial_username=None):
        super().__init__()
        self.initial_username = initial_username

    def compose(self) -> ComposeResult:
        """Just the pet"""
        self.pet = GitPet()
        yield self.pet

    def on_mount(self) -> None:
        """Check commits if username provided"""
        if self.initial_username:
            self.check_commits(self.initial_username)

    def check_commits(self, username):
        """Check commits in last 72h and update pet"""
        self.pet.update_pet(username, None)  # Show thinking/loading? We'll just show waiting until result.
        # Actually we don't have a thinking state now, so we'll set count to 0 temporarily
        self.pet.update_pet(username, 0)

        try:
            url = f"https://api.github.com/users/{username}/events/public"
            headers = {
                'Accept': 'application/vnd.github.v3+json',
                'User-Agent': 'GitPet'
            }

            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code == 404 or response.status_code != 200:
                self.pet.update_pet(username, None)  # error -> sad
                return

            events_data = response.json()

            if not events_data:
                self.pet.update_pet(username, 0)
                return

            # Calculate commits in last 72 hours
            now = datetime.now(timezone.utc)
            cutoff = now - timedelta(hours=72)
            commit_count = 0

            for event in events_data:
                if event['type'] == 'PushEvent':
                    event_time = datetime.strptime(
                        event['created_at'],
                        '%Y-%m-%dT%H:%M:%SZ'
                    ).replace(tzinfo=timezone.utc)

                    if event_time >= cutoff:
                        # Count commits in this push
                        commits = event.get('payload', {}).get('commits', [])
                        commit_count += len(commits)

            self.pet.update_pet(username, commit_count)

        except Exception:
            self.pet.update_pet(username, None)  # error -> sad

def main():
    """Just show the pet"""
    username = sys.argv[1] if len(sys.argv) > 1 else None
    app = GitPetApp(username)
    app.run()

if __name__ == "__main__":
    main()
