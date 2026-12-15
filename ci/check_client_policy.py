"""Preflight signed server-info using only Compose configuration, never key bytes."""
import json
from pathlib import Path
import re
import subprocess
import sys


KEY_ID = r'[A-Za-z0-9._-]{1,64}'
# Web rejects the legacy server-info identity and trivial zero/identity encodings.
REJECTED_PINS = ('9CuBHPRFWVKp_QlOKHBDN08P2IyJv2NqDTs_BFve1r4', 'A' * 43, 'AQ' + 'A' * 41)
POLICY = 'APPFLOWY_OFFICIAL_CLIENT_POLICY_'


def unique_object(pairs):
    values = dict(pairs)
    if len(values) != len(pairs):
        raise ValueError('Duplicate pin')
    return values


def validate(services):
    cloud = services['appflowy_cloud']
    env = cloud['environment']
    mode = env['APPFLOWY_OFFICIAL_CLIENT_MODE']
    issuer = 'client_enrollment' in services
    if mode not in ('off', 'protect', 'enforce') or (mode == 'enforce' and not issuer):
        raise ValueError('Invalid client mode or missing native enrollment service')
    if (env[POLICY + 'NATIVE_SIGNING'] != str(mode != 'off' and issuer).lower()
            or env[POLICY + 'WEB_SESSION'] != 'false'):
        raise ValueError('Advertised transports do not match the Compose deployment')
    path = env[POLICY + 'KEY_FILE']
    mounts = [m for m in cloud['volumes'] if m['target'] == path]
    if len(mounts) != 1 or mounts[0]['type'] != 'bind' or not mounts[0].get('read_only'):
        raise ValueError('Expected one read-only Cloud policy key mount')
    source = Path(mounts[0]['source']).resolve()
    for name, service in services.items():
        if name != 'appflowy_cloud':
            for mount in service.get('volumes', []):
                if mount['type'] == 'bind' and source.is_relative_to(Path(mount['source']).resolve()):
                    raise ValueError('Another container can read the policy key')
    kid = env[POLICY + 'KEY_ID']
    revision = env[POLICY + 'REVISION']
    if not re.fullmatch(KEY_ID, kid):
        raise ValueError('Invalid policy key ID')
    if not re.fullmatch('[1-9][0-9]{0,15}', revision) or int(revision) > 9007199254740991:
        raise ValueError('Invalid policy revision')
    web = services['appflowy_web']['environment']
    origin = env['APPFLOWY_OFFICIAL_CLIENT_ORIGIN']
    match = re.fullmatch(r'https://[a-z0-9.-]+(?::([1-9][0-9]{0,4}))?', origin)
    if (not match or (match[1] and (int(match[1]) > 65535 or match[1] == '443'))
            or origin != env['APPFLOWY_BASE_URL'] or origin != web['APPFLOWY_BASE_URL']):
        raise ValueError('Cloud, Web and client policy must use the same HTTPS API origin')
    if web.get('APPFLOWY_WEB_POLICY_KEYS') is not None:
        keys = json.loads(web['APPFLOWY_WEB_POLICY_KEYS'], object_pairs_hook=unique_object)
        pins = keys[origin]
        if (len(keys) != 1 or not isinstance(pins, dict) or len(pins) > 8 or kid not in pins
                or any(not re.fullmatch(KEY_ID, name) or pin in REJECTED_PINS or
                       not re.fullmatch(r'[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]', pin)
                       for name, pin in pins.items())):
            raise ValueError('Invalid Web policy pin map')


def main():
    try:
        # Compose diagnostics can contain interpolated credentials. Never echo either stream.
        result = subprocess.run(['docker', 'compose', 'config', '--format', 'json'],
                                cwd=Path(__file__).resolve().parents[1], capture_output=True,
                                check=True, timeout=45)
        validate(json.loads(result.stdout)['services'])
    except (KeyError, TypeError, ValueError, OSError, subprocess.SubprocessError):
        sys.exit('Signed client policy preflight failed. Check the Compose overlay, key mount, '
                 'key ID, revision, origin, Web pins and enrollment settings.')
    print('Signed client policy configuration passed. Verify live signatures before rollout.')


if __name__ == '__main__':
    main()
