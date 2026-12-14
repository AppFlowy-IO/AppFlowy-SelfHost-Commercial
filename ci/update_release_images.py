#!/usr/bin/env python3
"""Prepare a reviewed deployment-image update from a publisher notification."""
import argparse
import json
import os
from pathlib import Path
import re

import yaml

from images import ROOT, command

SOURCES = {
    'cloud': 'AppFlowy-IO/AppFlowy-Docker-CI',
    'web': 'AppFlowy-IO/AppFlowy-Web',
    'admin': 'AppFlowy-IO/AppFlowy-Docker-CI',
}
SERVICES = {
    'gotrue': ('gotrue', 'gotrue'),
    'appflowy_cloud': ('appflowy_cloud', 'appflowy-cloud'),
    'appflowy_worker': ('appflowy_worker', 'appflowy-worker'),
    'appflowy_search': ('appflowy_search', 'appflowy-search'),
    'appflowy_mcp': ('appflowy_mcp', 'appflowy-mcp'),
    'appflowy_backup': ('appflowy_backup', 'appflowy-backup'),
    # Compose only: the Swarm and Helm files do not install the optional log reader.
    'appflowy_log_collector': ('appflowy_log_collector', None),
    'ai': ('appflowy_ai', 'appflowy-ai'),
    'appflowy_web': ('appflowy_web', 'appflowy-web'),
    'admin_frontend': ('admin_frontend', 'admin-frontend'),
}
DEFAULT_SERVICES = {
    'cloud': ['appflowy_cloud', 'appflowy_worker', 'appflowy_search', 'appflowy_mcp'],
    'web': ['appflowy_web'],
    'admin': ['admin_frontend'],
}
# MCP's routes and settings, and the guides that describe them, follow AppFlowy-Cloud-Premium files
# and must match the appflowy_mcp image that serves them. Each entry is (path here, the part that is
# MCP's, the server source when it is not the same path). Nothing compares the repositories, so a
# PR that changes that image asks its reviewer to port the server's changes in a separate PR first.
# docs/RELEASE_IMAGES.md lists the same copies and their deliberate differences from the server.
MCP_COPIES = (
    ('docker/nginx/nginx.conf', 'the MCP locations', '`nginx/nginx.conf`'),
    ('helm/appflowy-cloud/templates/ingress-mcp.yaml', 'the whole file', None),
    ('helm/appflowy-cloud/templates/_helpers.tpl', 'the `appflowy.mcp.*` helpers', None),
    ('helm/appflowy-cloud/templates/appflowy-mcp/deployment.yaml', 'the whole file', None),
    ('helm/appflowy-cloud/templates/appflowy-mcp/service.yaml', 'the whole file', None),
    ('helm/appflowy-cloud/templates/observability/servicemonitor-appflowy-mcp.yaml', 'the whole file', None),
    ('helm/appflowy-cloud/values.yaml', '`appflowy-mcp` and `ingress.mcp`', None),
    ('docker-compose.yml', 'the MCP settings for `appflowy_cloud`, `ai` and `appflowy_mcp`', None),
    ('deploy.env', 'the MCP section', None),
    ('docs/docker-compose.md', 'the MCP route table and settings',
     "the MCP locations in `nginx/nginx.conf` and `deploy.env`'s MCP section"),
    ('helm/appflowy-cloud/README.md', 'the MCP Ingress path table and `appflowy-mcp` rows',
     "`ingress-mcp.yaml` and `values.yaml`'s `appflowy-mcp`"),
)
MCP_DIFFERENCES_URL = ('https://github.com/AppFlowy-IO/AppFlowy-SelfHost-Commercial/blob/main/docs/RELEASE_IMAGES.md'
                       '#deliberate-differences-from-the-server')
# The AppFlowy-Cloud-Premium commit (PR #1521's merge into main) the copies were last compared with.
# It is the baseline only while appflowy_mcp is unpinned; once it is pinned, the pinned image's build is.
MCP_COPIES_BASELINE = '0fda6b6188273cc8e355714d3ab133827c7462db'
DIGEST = re.compile(r'sha256:[0-9a-f]{64}')
# An image an installation may replace: the release pin is the default inside the expression.
OVERRIDE = re.compile(r'([^${}]*)\$\{([A-Z_]+):-([^}]+)\}')
VERSION = re.compile(r'v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
                     r'(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?')


def version_key(tag):
    match = VERSION.fullmatch(tag)
    if not match or len(tag) > 120:
        raise ValueError('Expected a version tag such as 0.20.0 or v0.20.0; moving aliases are not releases')
    prerelease = match[4]
    parts = tuple((0, int(part)) if part.isdigit() else (1, part)
                  for part in prerelease.split('.')) if prerelease else ()
    return (*map(int, match.group(1, 2, 3)), prerelease is None, parts)


def notification(event_name, event):
    if event_name == 'repository_dispatch' and event.get('action') == 'selfhost-images-published':
        payload = event['client_payload']
        source = payload['source']
        if payload.get('source_repository') != SOURCES.get(source):
            raise ValueError('Unexpected publisher repository')
        services = payload['services']
        tag = payload['tag']
        url = payload.get('source_url', '')
    elif event_name == 'workflow_dispatch':
        payload = event['inputs']
        source, tag = payload['source'], payload['tag']
        services = ([part.strip() for part in payload['services'].split(',')]
                    if payload.get('services') else DEFAULT_SERVICES.get(source, []))
        url = ''
    else:
        raise ValueError('Unsupported release event')
    if source not in SOURCES or not isinstance(tag, str):
        raise ValueError('Unknown release source or invalid tag')
    if url and not re.fullmatch(r'https://github\.com/' + re.escape(SOURCES[source])
                               + r'/(?:actions/runs/[0-9]+|releases/tag/[0-9A-Za-z_.%-]+)', url):
        raise ValueError('Unexpected release provenance URL')
    return source, tag, services, url


def release_digest(reference):
    """Pin the index, preserving both supported CPU architectures."""
    manifest = json.loads(command('docker', 'buildx', 'imagetools', 'inspect', reference,
                                  '--format', '{{json .Manifest}}'))
    digest = manifest.get('digest', '')
    platforms = {(row.get('platform', {}).get('os'), row.get('platform', {}).get('architecture'))
                 for row in manifest.get('manifests', [])}
    if not DIGEST.fullmatch(digest):
        raise ValueError(reference + ': missing or invalid image-index digest')
    if not {('linux', 'amd64'), ('linux', 'arm64')} <= platforms:
        raise ValueError(reference + ': release images must support linux/amd64 and linux/arm64')
    return digest


def block(text, key):
    indentation = re.match(r' *', key)[0]
    match = re.search(r'^' + re.escape(key) + r':\n.*?(?=^' + indentation
                      + r'[^\s#][^\n]*:\n|\Z)', text, re.M | re.S)
    if not match:
        raise ValueError('Missing YAML block: ' + key)
    return match


def image_tag(reference):
    reference = re.sub(r'\$\{[A-Z_]+:-([^}]+)\}', r'\1', reference)
    return reference.split('@')[0].rsplit(':', 1)[-1]


def update_branch(source, tag, services):
    branch = f'automation/image-updates/{source}-{tag}'
    if source == 'cloud':
        # A later GoTrue-only build of the same version must not replace an open Cloud/Worker PR.
        branch += '-' + '-'.join(service.removeprefix('appflowy_') for service in sorted(services))
    return branch


def prepare_update(root, source, tag, services, resolve=release_digest):
    if source not in SOURCES or not isinstance(tag, str):
        raise ValueError('Unknown release source or invalid tag')
    # Defense in depth: test events never inspect a registry or modify a file.
    if tag.endswith('_test'):
        return [], 'Test image tags are ignored'
    proposed = version_key(tag)
    allowed = (set(SERVICES) - {'appflowy_web', 'admin_frontend'} if source == 'cloud'
               else set(DEFAULT_SERVICES[source]))
    if (not isinstance(services, list) or not services or any(not isinstance(item, str) for item in services)
            or len(services) != len(set(services)) or not set(services) <= allowed):
        raise ValueError('The release must identify unique services published by its source')
    if ('appflowy_cloud' in services) != ('appflowy_worker' in services):
        raise ValueError('Cloud and Worker must be updated together')

    compose_path = root / 'docker-compose.yml'
    helm_path = root / 'helm/appflowy-cloud/values.yaml'
    compose, helm = compose_path.read_text(), helm_path.read_text()
    config, chart = yaml.safe_load(compose), yaml.safe_load(helm)
    for service in services:
        previous = config['services'][service]['image']
        old_tag = image_tag(previous)
        if VERSION.fullmatch(old_tag) and version_key(old_tag) > proposed:
            return [], f'Ignored stale {tag} notification: {service} already uses {old_tag}'

    changes = []
    for service in sorted(services):
        repository, helm_key = SERVICES[service]
        repository = 'appflowyinc/' + repository
        override = OVERRIDE.fullmatch(config['services'][service]['image'])
        if override and override[1] not in ('', repository + ':'):
            raise ValueError(service + ': unexpected image override prefix')
        previous = override[1] + override[3] if override else config['services'][service]['image']
        if previous.split(':', 1)[0].split('@')[0] != repository:
            raise ValueError(service + ': unexpected Compose image repository')
        if helm_key and chart[helm_key]['image']['repository'] != repository:
            raise ValueError(service + ': unexpected Helm image repository')
        digest = resolve(repository + ':' + tag)
        if not DIGEST.fullmatch(digest):
            raise ValueError(service + ': invalid image digest')
        old_digest = previous.partition('@')[2]
        if (old_digest and VERSION.fullmatch(image_tag(previous))
                and version_key(image_tag(previous)) == proposed and old_digest != digest):
            raise ValueError(service + ': an existing release tag was republished; publish a new version')
        reference = repository + ':' + tag + '@' + digest
        pinned = reference
        if override:
            prefix, variable, _ = override.groups()
            pinned = prefix + '${' + variable + ':-' + reference.removeprefix(prefix) + '}'
        service_block = block(compose, '  ' + service)
        updated, count = re.subn(r'^(    image:) [^\n]+$', lambda m: m[1] + ' ' + pinned,
                                 service_block[0], count=1, flags=re.M)
        if count != 1:
            raise ValueError(service + ': expected exactly one Compose image line')
        compose = compose[:service_block.start()] + updated + compose[service_block.end():]
        if previous != reference:
            changes.append((service, previous, reference))
        if not helm_key:
            continue

        chart_block = block(helm, helm_key)
        updated, count = re.subn(r'^    tag: [^\n]+$', lambda _: f'    tag: "{tag}"',
                                 chart_block[0], count=1, flags=re.M)
        if count != 1:
            raise ValueError(service + ': expected exactly one Helm image tag')
        if re.search(r'^    digest:', updated, re.M):
            updated = re.sub(r'^    digest: [^\n]+$', lambda _: '    digest: ' + digest, updated, flags=re.M)
        else:
            updated = re.sub(r'^(    tag: [^\n]+\n)', lambda m: m[1] + '    digest: ' + digest + '\n',
                             updated, count=1, flags=re.M)
        helm = helm[:chart_block.start()] + updated + helm[chart_block.end():]

    # Do not leave a partially updated deployment when any selected image fails validation.
    if changes:
        compose_path.write_text(compose)
        helm_path.write_text(helm)
    return changes, 'Prepared exact image pins' if changes else 'Images are already pinned'


def auto_merge(changes):
    """An MCP image change waits for a separate PR that ports the copied MCP routes and settings."""
    return all(service != 'appflowy_mcp' for service, _, _ in changes)


def pull_request_body(source, tag, url, changes):
    body = [f'Update the published {source} images to `{tag}` with immutable multi-platform digests.', '',
            f'Publisher: [{SOURCES[source]}]({url or "https://github.com/" + SOURCES[source]})', '',
            '| Service | Previous image | Proposed image |', '| --- | --- | --- |']
    body += [f'| {service} | `{before}` | `{after}` |' for service, before, after in changes]
    mcp = [before for service, before, _ in changes if service == 'appflowy_mcp']
    body += ['', 'Compose, generated Swarm files, and Helm use the same image pins.',
             ('Web-only image updates run source validation and skip deployment/Backup integration.'
              if source == 'web' else
              'The integration checks use the proposed pins without CI baseline image overrides.'),
             ('Auto-merge is off because the MCP image changed: merge it after the PR that ports the MCP '
              'copies below. ' if mcp else 'Auto-merge waits for the required CI checks. ')
             + 'This PR does not deploy services.', '']
    if mcp:
        body += ['The MCP image changed. These MCP routes and settings, and the guides that describe them, follow '
                 'AppFlowy-Cloud-Premium files at the same paths unless a line names the server source. Compare '
                 'them with the server commit the publisher run built, not the server tag with the same number:', '']
        body += [f'- [ ] `{path}`: {part}' + (f' (server: {server})' if server else '')
                 for path, part, server in MCP_COPIES]
        body += ['', f'Keep the [deliberate differences from the server]({MCP_DIFFERENCES_URL}).', '',
                 "Port the server's changes in a separate PR against the default branch and merge it before this one. "
                 'Do not push them to this branch: a repeated notification for these images rebuilds it from the '
                 'default branch and drops commits added by hand. Once the port has merged, update this branch '
                 'from the default branch so the checks run with the ported files, then merge it.', '']
        if not DIGEST.search(mcp[0]):
            body += ['The previous MCP image is unpinned. The copies were last compared with server commit '
                     f'`{MCP_COPIES_BASELINE}` (PR #1521), so port the server changes since that commit.', '']
    return '\n'.join(body)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--event', type=Path, default=os.environ.get('GITHUB_EVENT_PATH'), required=False)
    parser.add_argument('--body', type=Path, required=True)
    args = parser.parse_args()
    if not args.event:
        parser.error('--event or GITHUB_EVENT_PATH is required')
    source, tag, services, url = notification(os.environ['GITHUB_EVENT_NAME'], json.loads(args.event.read_text()))
    changes, reason = prepare_update(ROOT, source, tag, services)
    print(reason)
    if changes:
        args.body.write_text(pull_request_body(source, tag, url, changes))
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with open(output, 'a') as stream:
            stream.write('changed=' + str(bool(changes)).lower() + '\n')
            if changes:
                stream.write(f'source={source}\ntag={tag}\nbranch={update_branch(source, tag, services)}\n'
                             f'auto_merge={str(auto_merge(changes)).lower()}\n')


if __name__ == '__main__':
    main()
