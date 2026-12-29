"""Proof of coverage, NOT a collector: what can Instaloader retrieve WITHOUT logging in?
Tests only a public baseline account (default: instagram), the hashtag 'nagpur', and comments on one public post.
Logs capability + exception class only (no content, no usernames). No login, no cookies, nothing stored."""
import os, sys, itertools

def probe(name, fn):
    try:
        n = fn(); print(f"[OK]      {name}: {n}")
        return True
    except Exception as e:   # classify, don't crash: the point is to learn what is blocked
        print(f"[BLOCKED] {name}: {type(e).__name__}")
        return False

def main():
    try: import instaloader
    except ImportError: sys.exit("pip install instaloader")
    L = instaloader.Instaloader(quiet=True, download_pictures=False, download_videos=False, save_metadata=False, max_connection_attempts=1, request_timeout=20)
    base = os.environ.get("POC_PROFILE", "instagram")
    res = {}
    prof = {}
    def profile_posts():
        prof["p"] = instaloader.Profile.from_username(L.context, base)
        posts = list(itertools.islice(prof["p"].get_posts(), 3)); prof["posts"] = posts
        return f"{len(posts)} posts (anonymous)"
    res["public profile posts"] = probe(f"public profile posts ({base})", profile_posts)
    res["post comments"] = probe("comments on one public post", lambda: f"{len(list(itertools.islice(prof['posts'][0].get_comments(), 5)))} comments" if prof.get("posts") else (_ for _ in ()).throw(RuntimeError("no post")))
    res["hashtag posts"] = probe("hashtag #nagpur posts", lambda: f"{len(list(itertools.islice(instaloader.Hashtag.from_name(L.context, 'nagpur').get_posts(), 3)))} posts")
    print("\nSUMMARY (anonymous access, from this machine):", res)
    print("If hashtag/comments are BLOCKED, keyword discovery of other people's Instagram content is not possible without a logged-in account.")

main()
