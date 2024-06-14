from datetime import datetime, timezone

from declarativex import BaseClient, HeaderAuth, http, rate_limiter

from reff import Config

from .schemas import (
    HistoryItem,
    ListItem,
    Profile,
)


@rate_limiter(1000, 5 * 60)
class _TraktClient(BaseClient):
    base_url = "https://api.trakt.tv"
    default_headers = {
        "Content-Type": "application/json",
        "trakt-api-version": "2",
    }
    auth = HeaderAuth("trakt-api-key", Config.TRAKT_CLIENT_ID)

    @http("GET", "/users/{user_slug}")
    async def profile(self, user_slug: str) -> Profile: ...

    @http("GET", "/users/{user_slug}/stats")
    async def stats(self, user_slug: str) -> dict: ...

    @http("GET", "/users/{user_slug}/history")
    async def recent_history(
        self, user_slug: str, start_at: str | None = None
    ) -> list[HistoryItem]: ...

    @http("GET", "/users/{user_slug}/watchlist")
    async def watchlist(self, user_slug: str) -> list[ListItem]: ...

    def now_utc_iso8601(self):
        """Return current UTC time in Trakt Compatible ISO8601."""
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


TraktClient = _TraktClient()
