import time
import logging
import httpx
from .config import Settings

log = logging.getLogger(__name__)

class ServiceError(Exception):
    def __init__(self, message, *, uncertain=False):
        super().__init__(message)
        self.uncertain = uncertain

class ServiceClient:
    def __init__(self, settings: Settings, client=None):
        self.settings = settings
        self.client = client or httpx.Client(timeout=settings.timeout, limits=httpx.Limits(max_connections=20,max_keepalive_connections=10), follow_redirects=False, trust_env=False)
        self.owns_client = client is None

    def close(self):
        if self.owns_client: self.client.close()

    def request(self, service, method, path, *, params=None, body=None):
        url = self.settings.urls[service]+path
        start = time.monotonic()
        attempts = 3 if method=='GET' else 1
        for attempt in range(attempts):
            try:
                r = self.client.request(method,url,params=params,json=body)
                if r.status_code in (429,502,503,504) and attempt+1<attempts:
                    time.sleep(0.2*2**attempt); continue
                if r.status_code>=400 or not 200<=r.status_code<300:
                    uncertain = method!='GET' and (r.status_code>=500 or 300<=r.status_code<400)
                    raise ServiceError(f'{service} returned HTTP {r.status_code}.' + (' Write outcome unknown; verify before retrying.' if uncertain else ''),uncertain=uncertain)
                try: result = r.json()
                except ValueError: raise ServiceError('Invalid JSON from service. Verify write outcome before retrying.' if method!='GET' else 'Invalid JSON from service.',uncertain=method!='GET')
                if not isinstance(result,(dict,list)):
                    raise ServiceError('Unexpected API response type.',uncertain=method!='GET')
                log.info('service=%s method=%s status=%s duration_ms=%d',service,method,r.status_code,(time.monotonic()-start)*1000)
                return result
            except httpx.TransportError as exc:
                if attempt+1<attempts: time.sleep(0.2*2**attempt); continue
                raise ServiceError(f'{service} network error ({type(exc).__name__}).'+(' Write outcome unknown; verify before retrying.' if method!='GET' else ''),uncertain=method!='GET') from None
