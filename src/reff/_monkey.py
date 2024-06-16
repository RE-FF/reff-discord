from urllib.parse import urljoin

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


@property
def EndpointConfiguration_url_template(self):
    """
    The behavior of `urljoin` is a bit confusing. This patch adjusts `base_url`
    and `path` to produce more expected output similar to concatenating `base_url` and `path`

    >>> base_url = "https://api.themoviedb.org/3"
    >>> path = "/media/1246/images"
    >>> expected = "https://api.themoviedb.org/3/media/1246/images"

    >>> urljoin(base_url, "/media/1246/images")
    'https://api.themoviedb.org/media/1246/images'  # WRONG, "/3" is stripped from the base_url

    >>> urljoin(base_url + "/", "media/1246/images")
    'https://api.themoviedb.org/3/media/1246/images  # CORRECT

    For more explanation about urljoin behavior:
    https://stackoverflow.com/questions/10893374/python-confusions-with-urljoin
    """
    return urljoin(f"{self.client_configuration.base_url}/", self.path.lstrip("/"))


# Patch em' all!
def monkey_patch():
    setattr(declarativex, "global_client", None)
    declarativex.executors.AsyncExecutor._execute = AsyncExecutor_execute
    declarativex.models.EndpointConfiguration.url_template = (  # type: ignore
        EndpointConfiguration_url_template
    )
