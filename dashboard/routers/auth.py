from fastapi import APIRouter, Request
from fastapi.responses import RedirectResponse
import httpx
import os

router = APIRouter()


def _discord_auth_url() -> str:
    client_id = os.getenv("DISCORD_CLIENT_ID", "")
    callback = os.getenv("CALLBACK_URL", "http://localhost:8000/auth/callback")
    return (
        f"https://discord.com/api/oauth2/authorize"
        f"?client_id={client_id}"
        f"&redirect_uri={callback}"
        f"&response_type=code"
        f"&scope=identify+guilds"
    )


@router.get("/login")
async def login():
    return RedirectResponse(url=_discord_auth_url())


@router.get("/callback")
async def callback(request: Request, code: str = None, error: str = None):
    if error or not code:
        return RedirectResponse(url="/")

    client_id = os.getenv("DISCORD_CLIENT_ID", "")
    client_secret = os.getenv("DISCORD_CLIENT_SECRET", "")
    callback_url = os.getenv("CALLBACK_URL", "http://localhost:8000/auth/callback")

    async with httpx.AsyncClient() as client:
        token_resp = await client.post(
            "https://discord.com/api/oauth2/token",
            data={
                "client_id": client_id,
                "client_secret": client_secret,
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": callback_url,
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        token_data = token_resp.json()
        access_token = token_data.get("access_token")

        if not access_token:
            return RedirectResponse(url="/")

        user_resp = await client.get(
            "https://discord.com/api/users/@me",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        guilds_resp = await client.get(
            "https://discord.com/api/users/@me/guilds",
            headers={"Authorization": f"Bearer {access_token}"},
        )

        user = user_resp.json()
        guilds = guilds_resp.json()

    if not isinstance(guilds, list):
        guilds = []

    manageable = [g for g in guilds if (int(g.get("permissions", "0")) & 0x20) == 0x20]

    request.session["user"] = user
    request.session["guilds"] = manageable
    request.session["access_token"] = access_token

    return RedirectResponse(url="/")


@router.get("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/")
