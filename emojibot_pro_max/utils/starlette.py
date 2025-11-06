import logging

from slack_bolt.adapter.starlette.async_handler import AsyncSlackRequestHandler
from slack_sdk.errors import SlackApiError
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse
from starlette.responses import JSONResponse
from starlette.routing import Route

from emojibot_pro_max.config import config
from emojibot_pro_max.env import env

logger = logging.getLogger(__name__)

req_handler = AsyncSlackRequestHandler(env.app)


async def endpoint(req: Request):
    return await req_handler.handle(req)


async def health(req: Request):
    try:
        await env.slack_client.api_test()
        slack_healthy = True
    except Exception:
        slack_healthy = False

    return JSONResponse(
        {
            "healthy": slack_healthy,
            "slack": slack_healthy,
        }
    )


async def oauth_redirect(req: Request):
    code = req.query_params.get("code")
    state = req.query_params.get("state")
    error = req.query_params.get("error")

    if error:
        logger.error(f"OAuth error: {error}")
        return HTMLResponse(
            content=f"<html><body><h1>OAuth Error</h1><p>{error}</p></body></html>",
            status_code=400,
        )

    if not code or not state:
        return HTMLResponse(
            content="<html><body><h1>OAuth Error</h1><p>Missing code or state parameter</p></body></html>",
            status_code=400,
        )

    try:
        response = await env.slack_client.oauth_v2_access(
            client_id=config.slack.client_id,
            client_secret=config.slack.client_secret,
            code=code,
            redirect_uri=config.slack.redirect_uri,
        )

        if not response.get("ok"):
            error_msg = response.get("error", "Unknown error")
            logger.error(f"OAuth token exchange failed: {error_msg}")
            return HTMLResponse(
                content=f"<html><body><h1>OAuth Error</h1><p>Failed to exchange code for token: {error_msg}</p></body></html>",
                status_code=400,
            )

        return HTMLResponse(
            content="""
            <html>
            <body>
                <h1>✅ Authorization Successful!</h1>
                <p>You have successfully authorized the app. You can now close this window and return to Slack.</p>
                <script>
                    setTimeout(function() {
                        window.close();
                    }, 3000);
                </script>
            </body>
            </html>
            """,
            status_code=200,
        )

    except SlackApiError as e:
        logger.error(f"Slack API error during OAuth: {e}")
        return HTMLResponse(
            content=f"<html><body><h1>OAuth Error</h1><p>Slack API error: {e.response.get('error', str(e))}</p></body></html>",
            status_code=500,
        )
    except Exception as e:
        logger.exception("Unexpected error during OAuth callback")
        return HTMLResponse(
            content=f"<html><body><h1>OAuth Error</h1><p>Unexpected error: {str(e)}</p></body></html>",
            status_code=500,
        )


app = Starlette(
    debug=True if config.environment != "production" else False,
    routes=[
        Route(path="/slack/events", endpoint=endpoint, methods=["POST"]),
        Route(path="/slack/oauth_redirect", endpoint=oauth_redirect, methods=["GET"]),
        Route(path="/health", endpoint=health, methods=["GET"]),
    ],
    lifespan=env.enter,
)
