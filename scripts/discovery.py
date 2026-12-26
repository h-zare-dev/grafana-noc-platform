"""One-way discovery v1 refresh. Python 3.10+ standard library."""
import argparse
import fcntl
import http.client
import ipaddress
import json
import os
from pathlib import Path
import re
import ssl
import stat
import tempfile
import time
from urllib.parse import urlsplit


FIELDS = ('instance', 'server_id', 'country', 'provider', 'role', 'environment', 'pool')
LIMIT = 4 * 1024 * 1024


def endpoint(host, port):
    if not isinstance(host, str) or '%' in host or not re.fullmatch(r'[0-9]{1,5}', str(port)) or not 1 <= int(port) <= 65535:
        raise ValueError('invalid endpoint')
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        if len(host) > 253 or re.fullmatch('[0-9.]+', host) or not all(
                re.fullmatch('[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?', part) for part in host.split('.')):
            raise ValueError('invalid DNS name') from None
        address = host.lower()
    return f'[{address}]:{int(port)}' if ':' in str(address) else f'{address}:{int(port)}'


def validate(rows, full=True):
    if not isinstance(rows, list) or not rows:
        raise ValueError('missing or empty snapshot')
    ids, names, targets = set(), set(), set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'targets', 'labels'}:
            raise ValueError('invalid record')
        labels, values = row['labels'], row['targets']
        if not isinstance(labels, dict) or set(labels) != set(FIELDS if full else ['instance']):
            raise ValueError('invalid label set')
        if not all(isinstance(v, str) and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_ .,-]{0,127}', v) for v in labels.values()):
            raise ValueError('invalid label')
        if not isinstance(values, list) or len(values) != 1 or not isinstance(values[0], str):
            raise ValueError('expected one endpoint')
        host, _, port = values[0].rpartition(':')
        if host.startswith('[') and host.endswith(']') and ':' in host:
            host = host[1:-1]
        if endpoint(host, port) != values[0]:
            raise ValueError('noncanonical endpoint')
        name = labels['instance'].lower()
        sid = labels.get('server_id', name)
        if sid in ids or name in names or values[0] in targets:
            raise ValueError('duplicate identity or address')
        ids.add(sid)
        names.add(name)
        targets.add(values[0])
    data = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    if len(data) > LIMIT:
        raise ValueError('snapshot too large')
    return data


def atomic(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        try:
            tmp.write(data)
            tmp.flush()
            os.fchmod(tmp.fileno(), 0o644)
            os.fsync(tmp.fileno())
            os.replace(tmp.name, path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def publish(path, data, refresh=False):
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError('unsafe destination')
    previous = path.read_bytes() if path.exists() else None
    changed = previous != data
    if changed:
        if previous:
            atomic(path.with_name(path.name + '.previous'), previous)
        atomic(path, data)
    elif refresh:
        os.utime(path, None)
    return changed


def token(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_mode & 0o077 or info.st_uid != os.geteuid():
        raise ValueError('expected a private token file')
    value = path.read_text().strip()
    if not re.fullmatch(r'[!-~]{24,512}', value):
        raise ValueError('invalid token')
    return value


def connect(url, ca):
    parts = urlsplit(url)
    if parts.scheme != 'https' or not parts.hostname or parts.username is not None or parts.path not in ('', '/') or parts.query or parts.fragment:
        raise ValueError('expected HTTPS origin')
    return http.client.HTTPSConnection(parts.hostname, parts.port, timeout=10, context=ssl.create_default_context(cafile=ca))


def sync(origin, key, path, ca=None, metrics=None, ttl=180):
    with open(path.with_name('.' + path.name + '.lock'), 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        client = connect(origin, ca)
        try:
            client.request('GET', '/api/v1/discovery/node-exporters', headers={'Authorization': 'Bearer ' + token(key)})
            reply = client.getresponse()
            if reply.status != 200 or reply.headers.get_content_type() != 'application/json':
                raise ValueError('source unavailable')
            stamp = int(reply.headers['X-Snapshot-Unix'])
            data = reply.read(LIMIT + 1)
            if len(data) > LIMIT or not -5 <= time.time() - stamp <= ttl or not 1 <= ttl <= 86400:
                raise ValueError('stale or oversized snapshot')
            rows = json.loads(data)
            snapshot = validate(rows)
        finally:
            client.close()
        if metrics and metrics.resolve() == path.resolve():
            raise ValueError('separate metrics and target files')
        publish(path, snapshot)
        if metrics:
            lines = [f'noc_discovery_timestamp_seconds {stamp}', f'noc_discovery_targets {len(rows)}']
            lines += ['noc_discovery_expected{server_id="%s"} 1' % r['labels']['server_id'] for r in rows]
            atomic(metrics, ('\n'.join(lines) + '\n').encode())
        return len(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('origin')
    parser.add_argument('--token-file', required=True, type=Path)
    parser.add_argument('--output', type=Path, default=Path('targets/targets.json'))
    parser.add_argument('--metrics', type=Path)
    parser.add_argument('--ca')
    parser.add_argument('--ttl', type=int, default=180)
    args = parser.parse_args()
    try:
        print('Targets:', sync(args.origin, args.token_file, args.output, args.ca, args.metrics, args.ttl))
    except (OSError, ValueError, TypeError, http.client.HTTPException):
        parser.exit(1, 'DISCOVERY_SYNC_RETRY: check source, trust, snapshot freshness and local paths\n')
