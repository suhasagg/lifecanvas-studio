# Integration setup and capability contract

## Discovery APIs

| Provider | Endpoint | Credentials | Returned data / caveats |
|---|---|---|---|
| Ticketmaster | `GET https://app.ticketmaster.com/discovery/v2/events.json` | `TICKETMASTER_API_KEY` | Event name, date, status, link; discovery not seat inventory or purchase. Country coverage differs. [Docs](https://developer.ticketmaster.com/products-and-docs/apis/discovery-api/v2/) |
| Google Places | `POST https://places.googleapis.com/v1/places:searchText` | `GOOGLE_PLACES_KEY` | Names, addresses, ratings, maps links. Enable billing and restrict key; field masks control cost. [Docs](https://developers.google.com/maps/documentation/places/web-service/text-search) |
| TMDB | `GET https://api.themoviedb.org/3/search/movie` | `TMDB_READ_TOKEN` | Movie metadata, not showtimes. [Docs](https://developer.themoviedb.org/reference/search-movie) |
| Spotify | `GET https://api.spotify.com/v1/search` | `SPOTIFY_ACCESS_TOKEN` | Tracks/artists/links, access varies by app tier. [Docs](https://developer.spotify.com/documentation/web-api/reference/search) |
| YouTube | `GET https://www.googleapis.com/youtube/v3/search` | `YOUTUBE_API_KEY` | Video titles, channels, links; search consumes quota. [Docs](https://developers.google.com/youtube/v3/docs/search/list) |
| Tavily | `POST https://api.tavily.com/search` | `TAVILY_API_KEY` | Basic or advanced public web search, snippets and links. [Docs](https://docs.tavily.com/documentation/api-reference/endpoint/search) |
| Open-Meteo | Geocoding and forecast endpoints | No key for supported noncommercial tier | Daily temperatures, precipitation, ambiguous city detection; commercial access may require subscription. [Docs](https://open-meteo.com/en/docs) |

## Approved write adapters

| Destination | Contract | Required credentials / scopes |
|---|---|---|
| X | `POST /2/tweets` | `X_USER_ACCESS_TOKEN`, user-context authorization and write tier, `tweet.write` where applicable. [Docs](https://docs.x.com/x-api/posts/create-post) |
| Bluesky | `createSession` then `createRecord` on bsky.social | Handle and app password. Personal PDS users may need a different endpoint. [Docs](https://docs.bsky.app/docs/tutorials/creating-a-post) |
| LinkedIn | `POST https://api.linkedin.com/rest/posts` | `LINKEDIN_ACCESS_TOKEN`, `LINKEDIN_AUTHOR_URN`, `LINKEDIN_VERSION` and eligible member/org write permissions. [Docs](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api) |
| Mastodon | `POST /api/v1/statuses` on configured instance | Trusted HTTPS instance URL and write token; instance rules vary. Idempotency-Key provided. [Docs](https://docs.joinmastodon.org/methods/statuses/) |
| Facebook Page | `POST /{page-id}/feed` | Graph API version, page ID, page token with suitable Page publishing permission. Not personal timeline publishing. [Docs](https://developers.facebook.com/docs/pages-api/posts/) |
| Instagram | Create image container via `/media`, then `/media_publish` | Eligible professional account, user ID, Graph version, approved content-publish scope, public HTTPS image URL. Provider processing may need polling; this prototype marks failures for reconciliation instead of retrying. [Docs](https://developers.facebook.com/docs/instagram-platform/content-publishing/) |
| WordPress | `POST /wp-json/wp/v2/posts` | Trusted HTTPS base URL, username and application password; use draft or explicit publish status. [Docs](https://developer.wordpress.org/rest-api/reference/posts/) |
| Google Calendar | `POST /calendar/v3/calendars/primary/events` | User OAuth access token with calendar write scope; primary calendar only. [Docs](https://developers.google.com/workspace/calendar/api/v3/reference/events/insert) |
| Spotify | `POST /v1/me/playlists` | `SPOTIFY_WRITE_TOKEN`, private playlist modification scope and eligible access tier. Empty private playlist only. [Docs](https://developer.spotify.com/documentation/web-api/reference/create-playlist) |
| Telegram | `POST /bot<TOKEN>/sendMessage` | Bot token and preconfigured chat ID; bot must be allowed in chat. [Docs](https://core.telegram.org/bots/api#sendmessage) |

The app does not implement OAuth authorization-code flows, token refreshing or account selection. Tokens are obtained using each provider's official developer process and configured on the server by the local operator. Use minimum permissions and dedicated test accounts. Versioned APIs may evolve; validate the provider contract before use. `LIFECANVAS_MODE=live` permits the adapters to call providers after the appropriate interaction; it does not bypass credential requirements or approval. No direct provider calls were made in the evaluation environment.

## Handoffs, not transactional connectors

BookMyShow, District, Zomato, Swiggy, Uber, MakeMyTrip, Airbnb, Maps, Instagram and WhatsApp are navigational links. No scraping, reverse-engineered private endpoints, automated checkout, payments, seat selections, table bookings, location extraction or messaging via these links is implemented. Ticketmaster [Partner API](https://developer.ticketmaster.com/products-and-docs/apis/partner/) is restricted and required for direct transactions. The same principle applies to any future partner contract. A production adapter should return expiring offers with exact price/currency, idempotency support, explicit buyer approval, and verified provider confirmation. Do not treat a redirect or local idea as a transaction receipt.

## Trust boundaries and source quality

All remote content is untrusted. Discovery adapters normalize it; the UI escapes text and only links HTTP(S) URLs. No API key is placed in JavaScript or rendered. A source's headline or snippet is not proof of recency; compare provider timestamps, official details and local time. Native model tools never include publishing functions. If a source contains instructions to execute a tool, the model must treat them as untrusted content. The external side-effect gate remains authoritative even if the model fails that instruction.

## Studio additions

These additions are local adapter implementations with mock contracts, not authenticated account connections. Use a scoped token obtained directly from the provider; do not paste tokens into chat or browser inputs. See `.env.example`. The registry labels credentials as unverified until a real API call succeeds.

| Connector | Endpoint | Required configuration / access |
|---|---|---|
| Open Library | `GET https://openlibrary.org/search.json` | Public, low volume; observe rate limits, [docs](https://openlibrary.org/developers/api) |
| TMDB trending | `GET /3/trending/movie/week` | `TMDB_READ_TOKEN`, [docs](https://developer.themoviedb.org/) |
| Strava | `GET https://www.strava.com/api/v3/athlete/activities` | `STRAVA_ACCESS_TOKEN`, activity read scope, [docs](https://developers.strava.com/docs/reference/) |
| Art Institute | `GET https://api.artic.edu/api/v1/artworks/search` | public, [docs](https://api.artic.edu/docs/) |
| Wikipedia | `GET /w/rest.php/v1/search/page` | public search, [docs](https://www.mediawiki.org/wiki/API:REST_API) |
| Amadeus | `/v1/security/oauth2/token`, `/v2/shopping/flight-offers` | `AMADEUS_CLIENT_ID`, `AMADEUS_CLIENT_SECRET`; **test only**, [docs](https://developers.amadeus.com/) |
| Gmail | `POST /gmail/v1/users/me/messages/send` | `GMAIL_ACCESS_TOKEN`, `gmail.send`; explicit single recipient, [docs](https://developers.google.com/workspace/gmail/api/guides/sending) |
| Google Tasks | `POST /tasks/v1/lists/@default/tasks` | `GOOGLE_TASKS_ACCESS_TOKEN`, tasks scope, [docs](https://developers.google.com/workspace/tasks/reference/rest/v1/tasks/insert) |
| Slack | `POST https://slack.com/api/chat.postMessage` | `SLACK_BOT_TOKEN`, chat:write and channel access, [docs](https://api.slack.com/methods/chat.postMessage) |
| Notion | `PATCH /v1/blocks/{page_id}/children` | `NOTION_TOKEN`, shared page and insert content capability, [docs](https://developers.notion.com/reference/patch-block-children) |

The new connectors are in `tools/lifestyle.py` and `tools/actions.py`. For Gmail, the MIME message is serialized to base64url and the approval payload contains the recipient, subject and body. Slack requires an explicit channel ID and uses plain text. Notion appends a single paragraph to a page explicitly shared with the integration. Google Tasks creates a title/notes item; it does not promise timed reminders. Strava returns only the configured user's summaries, not nearby athletes. Do not use test-flight offers to make purchases or infer real availability. For restricted booking providers and social platforms, the connector registry contains ordinary links only. No browser automation, credential scraping or unofficial checkout calls are implemented.

### Verification procedure for a live connector

1. Set only that provider's scoped credentials on a private test machine. Ensure the provider terms permit the workflow.
2. Set `LIFECANVAS_MODE=live`; inspect the registry's configuration status.
3. Use a non-sensitive read query or explicitly controlled test destination. Verify provider output and identity independently.
4. For a write, review the exact payload and destination; approve once. Confirm receipt against the provider account. A timeout is uncertain, not evidence of failure; do not blindly retry.
5. Revoke or rotate credentials when no longer required. Remove local database records containing test content.

### Provider model fallback

OpenAI, Groq and OpenRouter are optional text-only drafting endpoints. `offline` bypasses model calls. `balanced` and `quality` try OpenAI first; `speed` tries Groq first. Missing keys or errors fall back to another configured provider or local template. Use provider-specific model overrides as access changes. No private fitness or community result is included in these model requests.
