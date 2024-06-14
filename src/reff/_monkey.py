import declarativex
import declarativex.executors
import declarativex.models
import httpx


async def AsyncExecutor_execute(self, request: declarativex.models.RawRequest):
    """Patch: Allow global httpx client

    Original behavior creates new clients for each requests.

    Relevant issue: https://github.com/floydya/declarativex/issues/41
    """
    httpx_request = request.to_httpx_request()
    if client := getattr(declarativex, "global_client", None):
        httpx_response = await self.wait_for(client=client, request=httpx_request)
    else:
        async with httpx.AsyncClient(
            follow_redirects=True,
            http2=bool(declarativex.executors.h2),
            proxies=self.endpoint_configuration.client_configuration.proxies,
        ) as client:
            httpx_response = await self.wait_for(client=client, request=httpx_request)

    return self.parse_response(
        httpx_request=httpx_request,
        httpx_response=httpx_response,
    )


# Patch em' all!
def monkey_patch():
    setattr(declarativex, "global_client", None)
    declarativex.executors.AsyncExecutor._execute = AsyncExecutor_execute
