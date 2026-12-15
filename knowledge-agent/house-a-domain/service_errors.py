"""Redacted, provider-neutral failure classification; never records credentials or raw errors."""
import socket,ssl,urllib.error

def classify(error,role,elapsed_ms,timeout_seconds):
    prefix='planner' if role=='query_understanding' else 'api'
    reason=getattr(error,'reason',None)
    result={'used':False,'provider':'gemini','role':role,'elapsedMs':elapsed_ms,'timeoutSeconds':timeout_seconds,'retryable':True,'attemptCount':getattr(error,'rag_attempt_count',1)}
    if isinstance(error,urllib.error.HTTPError):
        result.update(reason=prefix+'_http_'+str(error.code),failureKind='provider_http',httpStatus=error.code,retryable=error.code in {408,429,500,502,503,504})
    elif isinstance(error,(TimeoutError,socket.timeout)) or isinstance(reason,(TimeoutError,socket.timeout)):
        result.update(reason=prefix+'_timeout',failureKind='timeout')
    elif isinstance(error,ssl.SSLError) or isinstance(reason,ssl.SSLError):result.update(reason=prefix+'_tls_error',failureKind='tls',retryable=False)
    elif isinstance(error,socket.gaierror) or isinstance(reason,socket.gaierror):result.update(reason=prefix+'_dns_error',failureKind='dns')
    else:result.update(reason=prefix+'_connection_error',failureKind='connection')
    return result
