import asyncio
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from database import get_db
from services.cache_service import save_scan_history
from services.http_client import get_async_client
import httpx

router = APIRouter(prefix="/api/username", tags=["Username OSINT"])

PLATFORMS = {
    "GitHub": "https://github.com/{u}",
    "Reddit": "https://www.reddit.com/user/{u}/about.json",
    "Twitter/X": "https://twitter.com/{u}",
    "Instagram": "https://www.instagram.com/{u}/",
    "TikTok": "https://www.tiktok.com/@{u}",
    "Pinterest": "https://www.pinterest.com/{u}/",
    "Twitch": "https://www.twitch.tv/{u}",
    "Steam": "https://steamcommunity.com/id/{u}",
    "Medium": "https://medium.com/@{u}",
    "Dev.to": "https://dev.to/{u}",
    "GitLab": "https://gitlab.com/{u}",
    "Bitbucket": "https://bitbucket.org/{u}/",
    "YouTube": "https://www.youtube.com/@{u}",
    "Facebook": "https://www.facebook.com/{u}",
    "Snapchat": "https://www.snapchat.com/add/{u}",
    "Discord": "https://discord.com/users/{u}",
    "SoundCloud": "https://soundcloud.com/{u}",
    "Spotify": "https://open.spotify.com/user/{u}",
    "Threads": "https://www.threads.net/@{u}",
    "Telegram": "https://t.me/{u}",
    "WhatsApp": "https://wa.me/{u}",
    "LinkedIn": "https://www.linkedin.com/in/{u}",
    "Tumblr": "https://{u}.tumblr.com",
    "VK": "https://vk.com/{u}",
    "Weibo": "https://weibo.com/{u}",
    "Bilibili": "https://space.bilibili.com/{u}",
    "Kick": "https://kick.com/{u}",
    "Rumble": "https://rumble.com/c/{u}",
    "Vimeo": "https://vimeo.com/{u}",
    "Dailymotion": "https://www.dailymotion.com/{u}",
    "Bandcamp": "https://{u}.bandcamp.com",
    "Mixcloud": "https://www.mixcloud.com/{u}/",
    "Last.fm": "https://www.last.fm/user/{u}",
    "DeviantArt": "https://www.deviantart.com/{u}",
    "Behance": "https://www.behance.net/{u}",
    "ArtStation": "https://www.artstation.com/{u}",
    "Mastodon": "https://mastodon.social/@{u}",
    "Bluesky": "https://bsky.app/profile/{u}.bsky.social",
    "Quora": "https://www.quora.com/profile/{u}",
    "4chan": "https://boards.4channel.org/{u}/",
    "Lemon8": "https://www.lemon8-app.com/@{u}",
    "Likee": "https://likee.video/@{u}",
    "Triller": "https://triller.co/@{u}",
    "Meetup": "https://www.meetup.com/members/{u}/",
    "Product Hunt": "https://www.producthunt.com/@{u}",
}


async def _check_platform(client: httpx.AsyncClient, platform: str, url: str) -> dict:
    try:
        resp = await client.get(url)
        code = resp.status_code
        if code == 200:
            state = "found"
        elif code == 404:
            state = "not_found"
        else:
            state = "check_manual"
        return {
            "platform": platform,
            "url": url,
            "http_status": code,
            "state": state,
        }
    except httpx.TimeoutException:
        return {"platform": platform, "url": url, "http_status": None, "state": "timeout"}
    except httpx.HTTPError:
        return {"platform": platform, "url": url, "http_status": None, "state": "error"}


@router.get("/{username}")
async def check_username(
    username: str,
    only_found: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    clean_user = username.strip().lstrip("@")
    results = []

    async with get_async_client(timeout=6.0) as client:
        tasks = [
            _check_platform(client, name, template.format(u=clean_user))
            for name, template in PLATFORMS.items()
        ]
        results = await asyncio.gather(*tasks)

    if only_found:
        filtered = [r for r in results if r["state"] == "found"]
    else:
        filtered = results

    found_count = sum(1 for r in results if r["state"] == "found")
    payload = {
        "source": "username_osint",
        "indicator": clean_user,
        "indicator_type": "username",
        "status": "found" if found_count > 0 else "partial",
        "confidence": 75,
        "summary": f"Usuario '{clean_user}': {found_count} coincidencias directas (HTTP 200) de {len(PLATFORMS)} plataformas revisadas.",
        "data": {
            "username": clean_user,
            "total_checked": len(PLATFORMS),
            "found_count": found_count,
            "results": filtered,
        },
    }

    save_scan_history(
        db,
        module="username",
        indicator=clean_user,
        indicator_type="username",
        result_payload=payload,
    )
    return payload
