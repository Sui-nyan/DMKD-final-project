"""Bounded read-only SPARQL runner over registry-allowed graphs."""
import re

from kg_store import NamedNode, SnapshotError, query_json
from .domains import (
    domain_graph_iris,
    get_domain,
    required_house_filter,
    resolve_domain,
)

MAX_QUERY_CHARS = 12000
MAX_ROWS = 500
FORBIDDEN_KEYWORDS = (
    'SERVICE', 'FROM', 'LOAD', 'CLEAR', 'DROP', 'CREATE', 'INSERT',
    'DELETE', 'WITH', 'COPY', 'MOVE', 'ADD', 'CONSTRUCT', 'DESCRIBE',
)


class QueryError(ValueError):
    code = 'query_error'


class QueryValidationError(QueryError):
    code = 'invalid_query'


class DomainUnavailableError(QueryError):
    code = 'domain_unavailable'


class QueryExecutionError(QueryError):
    code = 'query_execution_failed'


def _sanitize(query):
    """Remove comments and string literals while preserving IRIs and syntax."""
    out = []
    i = 0
    n = len(query)
    while i < n:
        ch = query[i]
        if ch == '#':
            while i < n and query[i] not in '\r\n':
                i += 1
            out.append(' ')
            continue
        if ch in ('"', "'"):
            if query.startswith(ch * 3, i):
                i += 3
                while i < n and not query.startswith(ch * 3, i):
                    if query[i] == '\\':
                        i += 1
                    i += 1
                i = min(n, i + 3)
                out.append(' "" ')
                continue
            i += 1
            while i < n:
                if query[i] == '\\':
                    i += 2
                    continue
                if query[i] == ch:
                    i += 1
                    break
                i += 1
            out.append(' "" ')
            continue
        if ch == '<':
            end = query.find('>', i + 1)
            if end != -1:
                token = query[i:end + 1]
                if not re.search(r'\s', token):
                    out.append(token)
                    i = end + 1
                    continue
        out.append(ch)
        i += 1
    return ''.join(out)


def _split_declarations(sanitized):
    work = sanitized.strip()
    prefixes = {}
    while True:
        base = re.match(r'(?is)^BASE\s*<([^>]*)>\s*', work)
        if base:
            work = work[base.end():]
            continue
        prefix = re.match(r'(?is)^PREFIX\s+([A-Za-z][\w.-]*)?:\s*<([^>]*)>\s*', work)
        if prefix:
            prefixes[prefix.group(1) or ''] = prefix.group(2)
            work = work[prefix.end():]
            continue
        break
    return prefixes, work


def _mentions_iri(query, prefixes, iri):
    if '<' + iri + '>' in query:
        return True
    for prefix, namespace in prefixes.items():
        if iri.startswith(namespace):
            local = iri[len(namespace):]
            if local and re.fullmatch(r'[A-Za-z_][\w.-]*', local):
                pattern = (r'(?<![\w.-])' + re.escape(prefix) + ':' +
                           re.escape(local) + r'(?![\w.-])')
                if re.search(pattern, query):
                    return True
    return False


def validate_query(query, allowed_graphs=()):
    if not isinstance(query, str) or not query.strip():
        raise QueryValidationError('Query must be a non-empty string')
    if len(query) > MAX_QUERY_CHARS:
        raise QueryValidationError('Query length out of range')
    allowed = list(dict.fromkeys(str(g) for g in allowed_graphs))
    sanitized = _sanitize(query)
    prefixes, body = _split_declarations(sanitized)
    match = re.match(r'(?is)^\s*([A-Za-z]+)\b', body)
    kind = match.group(1).upper() if match else ''
    if kind not in {'SELECT', 'ASK'}:
        raise QueryValidationError('Only SELECT/ASK queries are allowed')
    without_iris = re.sub(r'<[^>]*>', ' <iri> ', body)
    for keyword in FORBIDDEN_KEYWORDS:
        if re.search(r'\b' + keyword + r'\b', without_iris, re.I):
            raise QueryValidationError('Forbidden SPARQL keyword: ' + keyword)
    for graph_match in re.finditer(r'(?i)\bGRAPH\s*<([^>]*)>', body):
        iri = graph_match.group(1)
        if iri not in allowed:
            raise QueryValidationError('Graph is outside the allowed scope: ' + iri)
    for graph_match in re.finditer(r'(?i)\bGRAPH\s+([A-Za-z][\w.-]*):([A-Za-z_][\w.-]*)', body):
        namespace = prefixes.get(graph_match.group(1))
        iri = namespace + graph_match.group(2) if namespace is not None else None
        if iri not in allowed:
            raise QueryValidationError('Graph is outside the allowed scope: ' + graph_match.group(0))
    return {'kind': kind, 'prefixes': prefixes, 'body': body, 'allowedGraphs': allowed}


def run_on_graphs(query, graphs, house=None, store=None, limit=MAX_ROWS,
                  require_listings_filter=False):
    """Execute against an explicit, already-scoped graph allowlist."""
    graph_list = list(dict.fromkeys(str(graph) for graph in graphs))
    if not graph_list:
        raise DomainUnavailableError('No allowed graphs were selected')
    if not isinstance(limit, int) or not 1 <= limit <= MAX_ROWS:
        raise QueryValidationError('limit must be between 1 and ' + str(MAX_ROWS))
    info = validate_query(query, graph_list)
    if require_listings_filter:
        required = required_house_filter('listings', house)
        if not _mentions_iri(info['body'], info['prefixes'], required['predicate']):
            raise QueryValidationError(
                'Listings queries in a house scope must include an h:house filter')
        if not re.search(r'["\']' + re.escape(required['value']) + r'["\']', query):
            raise QueryValidationError(
                'Listings house filter must use the current house scope value')
    nodes = [NamedNode(graph) for graph in graph_list]
    try:
        result = query_json(query, nodes, allowed=nodes, store=store)
    except SnapshotError:
        raise
    except Exception as error:
        raise QueryExecutionError('SPARQL execution failed: ' + str(error)) from error
    truncated = False
    if 'results' in result:
        bindings = result['results'].get('bindings', [])
        if len(bindings) > limit:
            result['results']['bindings'] = bindings[:limit]
            truncated = True
    return {
        'query': query,
        'kind': info['kind'],
        'graphs': graph_list,
        'result': result,
        'truncated': truncated,
    }


def run_query(query, domain, house=None, mode='formal', store=None, limit=MAX_ROWS):
    domain_id = resolve_domain(domain)
    definition = get_domain(domain_id)
    graphs = domain_graph_iris(domain_id, house=house, mode=mode)
    if not graphs:
        limitation = definition.get('limitation') or 'Domain has no queryable graphs'
        raise DomainUnavailableError(limitation)
    if definition.get('houseScoped') and house is None:
        raise QueryValidationError('House scope is required for domain: ' + domain_id)
    result = run_on_graphs(
        query, graphs, house=house, store=store, limit=limit,
        require_listings_filter=(domain_id == 'listings'))
    result['domain'] = domain_id
    return result
