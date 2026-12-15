"""Preflight direct client access and signed server-info using only Compose configuration, never key bytes."""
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
        raise ValueError('Duplicate key')
    return values


def https_origin(value):
    match = re.fullmatch(r'https://[a-z0-9.-]+(?::([1-9][0-9]{0,4}))?', value)
    return match and (not match[1] or (int(match[1]) <= 65535 and match[1] != '443'))


def bind(service, target):
    mounts = [m for m in service['volumes'] if m['target'] == target]
    if (len(mounts) != 1 or mounts[0]['type'] != 'bind' or not mounts[0].get('read_only')
            or mounts[0].get('bind', {}).get('create_host_path')):
        raise ValueError('Expected one read-only file or directory mount')
    return Path(mounts[0]['source']).resolve()


def validate(services):
    cloud = services['appflowy_cloud']
    env = cloud['environment']
    web = services['appflowy_web']['environment']
    mode = env['APPFLOWY_OFFICIAL_CLIENT_MODE']
    issuer = env.get('APPFLOWY_ENROLLMENT_CONFIG_FILE')
    session = env.get('APPFLOWY_WEB_SESSION_KEY_FILE')
    signing = env.get(POLICY + 'KEY_FILE')
    if mode not in ('off', 'protect', 'enforce') or (mode == 'off' and (issuer or session)):
        raise ValueError('Invalid client mode or active transport in off mode')
    if (mode == 'enforce' and not issuer) or (issuer and not env.get('APPFLOWY_OFFICIAL_CLIENT_KEYS')):
        raise ValueError('Enforcement needs enrollment and a public issuer registry')
    if mode != 'off' and env.get('APPFLOWY_OFFICIAL_CLIENT_KEYS') is not None:
        # The Cloud verifier checks the full key material and expiration at startup.
        registry = json.loads(env['APPFLOWY_OFFICIAL_CLIENT_KEYS'], object_pairs_hook=unique_object)
        if (not isinstance(registry, list) or not registry
                or any(not isinstance(entry, dict) or entry.get('client') != 'issuer' for entry in registry)):
            raise ValueError('Expected an issuer-only public registry')
    origin = env['APPFLOWY_OFFICIAL_CLIENT_ORIGIN']
    if mode != 'off' or signing:
        if (not https_origin(origin) or origin != env['APPFLOWY_BASE_URL']
                or origin != web['APPFLOWY_BASE_URL']):
            raise ValueError('Cloud, Web and client policy must use the same HTTPS API origin')
    if bool(session) != (web.get('APPFLOWY_WEB_BFF_ENABLED') == 'true'):
        raise ValueError('Inconsistent Web session settings')
    if session and (not https_origin(env['APPFLOWY_WEB_SESSION_ORIGIN'])
                    or env['APPFLOWY_WEB_SESSION_ORIGIN'] != env['APPFLOWY_WEB_URL']
                    or env['APPFLOWY_WEB_SESSION_GOTRUE_URL'] != origin + '/gotrue'):
        raise ValueError('Web session requires HTTPS and public GoTrue')
    private = []
    if issuer:
        private.append(bind(cloud, str(Path(issuer).parent)))
        bind(services['nginx'], '/etc/nginx/appflowy-enrollment')
    if session:
        private.append(bind(cloud, session))
        bind(services['nginx'], '/etc/nginx/appflowy-web-session')
    if signing:
        private.append(bind(cloud, signing))
    for i, source in enumerate(private):
        for other in private[:i]:
            if source.is_relative_to(other) or other.is_relative_to(source):
                raise ValueError('Use separate security mounts')
        for name, service in services.items():
            if name == 'appflowy_cloud':
                continue
            for mount in service.get('volumes', []):
                if mount['type'] == 'bind':
                    other = Path(mount['source']).resolve()
                    if source.is_relative_to(other) or other.is_relative_to(source):
                        raise ValueError('Another container can read a private file')
    if not signing:
        return
    if (env[POLICY + 'NATIVE_SIGNING'] != str(bool(issuer)).lower()
            or env[POLICY + 'WEB_SESSION'] != str(bool(session)).lower()):
        raise ValueError('Advertised transports do not match the Compose deployment')
    kid = env[POLICY + 'KEY_ID']
    revision = env[POLICY + 'REVISION']
    if not re.fullmatch(KEY_ID, kid):
        raise ValueError('Invalid policy key ID')
    if not re.fullmatch('[1-9][0-9]{0,15}', revision) or int(revision) > 9007199254740991:
        raise ValueError('Invalid policy revision')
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
        sys.exit('Client access preflight failed. Check the Compose overlay, key mount, '
                 'key ID, revision, origin, Web pins and enrollment settings.')
    print('Client access configuration passed. Verify enabled transports before rollout.')


if __name__ == '__main__':
    main()
