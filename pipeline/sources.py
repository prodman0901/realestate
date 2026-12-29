"""Registry of every source the system knows about, with honest access status.
'Active' is set by a job run; everything else is shown as-is so nothing pretends to be monitored."""
REGISTRY = [  # (source, access, default status, note)
 ("YouTube", "Official API (YouTube Data v3)", "Not configured", "Comments on Nagpur property videos. Needs YOUTUBE_API_KEY."),
 ("Reddit", "Official API (PRAW)", "Not configured", "Needs Reddit API app (REDDIT_CLIENT_ID/SECRET). Currently skipped by choice."),
 ("Instagram - own account", "Official API (Graph)", "Not configured", "Comments on YOUR Reels/posts only. Needs META_ACCESS_TOKEN + META_IG_USER_ID."),
 ("Facebook Page - own", "Official API (Graph)", "Not configured", "Comments on YOUR Page posts only. Needs META_ACCESS_TOKEN + META_PAGE_ID."),
 ("Instagram - other creators' posts", "None permitted", "Blocked", "No permitted API for others' comments; scraping breaks platform terms. Manual CSV import only."),
 ("Facebook public groups", "None permitted", "Blocked", "Login-walled, no API for group content. Manual CSV import only."),
 ("Telegram public communities", "Manual", "Manual import only", "Bots only see groups they belong to. Paste/import public questions."),
 ("Quora", "Manual", "Manual import only", "No public API. Paste/import questions."),
 ("Referral networks", "Manual", "Manual import only", "Log enquiries in Leads with channel 'Referral partner'."),
]
IMPORT_ALIASES = {"quora": "Quora", "telegram": "Telegram public communities", "facebook": "Facebook public groups", "instagram": "Instagram - other creators' posts"}
