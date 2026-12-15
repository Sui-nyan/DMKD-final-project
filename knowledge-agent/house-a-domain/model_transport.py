"""Bounded retries for transient HTTP failures; shares the configured timeout budget between attempts."""
import json,time,urllib.request,urllib.error

def request_json(request,timeout,transport=None):
    started=time.monotonic()
    for attempt in (1,2):
        remaining=timeout if attempt==1 else timeout-(time.monotonic()-started)
        if remaining<=0:raise TimeoutError('Model request deadline exceeded')
        try:
            if transport:result=transport(request,remaining)
            else:
                with urllib.request.urlopen(request,timeout=remaining) as response:result=json.load(response)
            return result,attempt
        except OSError as error:
            error.rag_attempt_count=attempt
            transient=isinstance(error,urllib.error.HTTPError) and error.code in {429,500,502,503,504}
            retry_after=error.headers.get('Retry-After') if getattr(error,'headers',None) else None
            if attempt==2 or not transient or (retry_after and (not retry_after.isdigit() or int(retry_after)>1)) or timeout-(time.monotonic()-started)<1:raise
            if isinstance(error,urllib.error.HTTPError):error.close()
            time.sleep(.25)
