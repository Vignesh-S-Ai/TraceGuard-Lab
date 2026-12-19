import os, json, base64, logging, urllib.request, urllib.error
import boto3
from botocore.config import Config

log = logging.getLogger()
log.setLevel(logging.INFO)
ECS = boto3.client('ecs', region_name=os.environ.get('AWS_REGION', 'ap-south-1'), config=Config(connect_timeout=2, read_timeout=3, retries={'max_attempts': 1}))
FALLBACK = os.environ.get('ORIGIN_FALLBACK_URL', '').rstrip('/')
CLUSTER = os.environ['ECS_CLUSTER']
SERVICE = os.environ['ECS_SERVICE']
PORT = int(os.environ.get('ORIGIN_PORT', '8001'))
DROP_REQ = {'host', 'content-length', 'connection', 'x-amzn-trace-id', 'transfer-encoding'}
DROP_RESP = {'transfer-encoding', 'connection', 'content-length', 'content-encoding'}

def discover_origin():
    listed = ECS.list_tasks(cluster=CLUSTER, serviceName=SERVICE, desiredStatus='RUNNING', maxResults=10)
    arns = listed.get('taskArns', [])
    if not arns:
        raise RuntimeError('No running ECS task found for configured service')
    described = ECS.describe_tasks(cluster=CLUSTER, tasks=arns)
    candidates = []
    for task in described.get('tasks', []):
        if task.get('lastStatus') != 'RUNNING' or task.get('desiredStatus') != 'RUNNING':
            continue
        for attachment in task.get('attachments', []):
            if attachment.get('type') != 'ElasticNetworkInterface':
                continue
            details = {item.get('name'): item.get('value') for item in attachment.get('details', [])}
            ip = details.get('privateIPv4Address')
            if ip:
                candidates.append((task.get('startedAt'), ip))
    if not candidates:
        raise RuntimeError('No RUNNING ECS task ENI with a private IPv4 address was found')
    candidates.sort(key=lambda item: item[0] or 0, reverse=True)
    return 'http://%s:%d' % (candidates[0][1], PORT)

def handler(event, context):
    try:
        try:
            origin = discover_origin()
        except Exception:
            log.exception('ECS task discovery failed; using last-known fallback origin')
            if not FALLBACK:
                raise
            origin = FALLBACK
        method = event.get('requestContext', {}).get('http', {}).get('method', 'GET').upper()
        path = event.get('rawPath') or '/'
        query = event.get('rawQueryString') or ''
        url = origin + path + (('?' + query) if query else '')
        headers = {k: v for k, v in (event.get('headers') or {}).items() if k.lower() not in DROP_REQ}
        body = event.get('body')
        data = base64.b64decode(body) if body and event.get('isBase64Encoded') else (body.encode('utf-8') if body else None)
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        remaining = max(1, min(20, int((context.get_remaining_time_in_millis() - 2000) / 1000)))
        try:
            with urllib.request.urlopen(req, timeout=remaining) as resp:
                payload, status = resp.read(), resp.status
                out_headers = {k: v for k, v in resp.headers.items() if k.lower() not in DROP_RESP}
        except urllib.error.HTTPError as exc:
            payload, status = exc.read(), exc.code
            out_headers = {k: v for k, v in exc.headers.items() if k.lower() not in DROP_RESP}
        if method == 'HEAD':
            payload = b''
        log.info(json.dumps({'event': 'proxy_request', 'method': method, 'path': path, 'status': status}))
        return {'statusCode': status, 'headers': out_headers, 'body': base64.b64encode(payload).decode('ascii'), 'isBase64Encoded': True}
    except Exception as exc:
        log.exception('Origin proxy request failed')
        return {'statusCode': 502, 'headers': {'content-type': 'application/json', 'cache-control': 'no-store'}, 'body': json.dumps({'detail': 'Origin proxy unavailable', 'error': type(exc).__name__})}
