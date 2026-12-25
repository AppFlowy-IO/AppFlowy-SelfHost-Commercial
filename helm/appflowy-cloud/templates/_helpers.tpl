{{/*
Expand the name of the chart.
*/}}
{{- define "appflowy.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
*/}}
{{- define "appflowy.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "appflowy.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "appflowy.labels" -}}
helm.sh/chart: {{ include "appflowy.chart" . }}
{{ include "appflowy.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- with .Values.global.labels }}
{{ toYaml . }}
{{- end }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "appflowy.selectorLabels" -}}
app.kubernetes.io/name: {{ include "appflowy.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Component labels - for subcharts
*/}}
{{- define "appflowy.componentLabels" -}}
{{ include "appflowy.labels" . }}
app.kubernetes.io/component: {{ .component }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "appflowy.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "appflowy.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
=============================================================================
Database Connection Helpers
=============================================================================
*/}}

{{/*
PostgreSQL host
*/}}
{{- define "appflowy.postgresql.host" -}}
{{- if .Values.global.postgresql.host }}
{{- .Values.global.postgresql.host }}
{{- else if .Values.postgresql.enabled }}
{{- printf "%s-postgresql" .Release.Name }}
{{- else }}
{{- fail "PostgreSQL host must be specified when postgresql.enabled is false" }}
{{- end }}
{{- end }}

{{/*
PostgreSQL port
*/}}
{{- define "appflowy.postgresql.port" -}}
{{- .Values.global.postgresql.port | default 5432 }}
{{- end }}

{{/*
PostgreSQL database
*/}}
{{- define "appflowy.postgresql.database" -}}
{{- .Values.global.postgresql.database | default "postgres" }}
{{- end }}

{{/*
PostgreSQL username
*/}}
{{- define "appflowy.postgresql.username" -}}
{{- .Values.global.postgresql.username | default "postgres" }}
{{- end }}

{{/*
PostgreSQL password secret name
*/}}
{{- define "appflowy.postgresql.secretName" -}}
{{- if .Values.global.postgresql.existingSecret }}
{{- .Values.global.postgresql.existingSecret }}
{{- else if .Values.postgresql.enabled }}
{{- printf "%s-postgresql" .Release.Name }}
{{- else }}
{{- printf "%s-postgresql-secret" (include "appflowy.fullname" .) }}
{{- end }}
{{- end }}

{{/*
PostgreSQL password secret key
*/}}
{{- define "appflowy.postgresql.secretKey" -}}
{{- if .Values.global.postgresql.existingSecret }}
{{- .Values.global.postgresql.secretKeys.password | default "postgres-password" }}
{{- else }}
{{- "postgres-password" }}
{{- end }}
{{- end }}

{{/*
PostgreSQL connection URL (for environment variable)
*/}}
{{- define "appflowy.postgresql.url" -}}
postgres://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@{{ include "appflowy.postgresql.host" . }}:{{ include "appflowy.postgresql.port" . }}/{{ include "appflowy.postgresql.database" . }}
{{- end }}

{{/*
PostgreSQL connection URL for GoTrue (with auth schema)
*/}}
{{- define "appflowy.postgresql.gotrueUrl" -}}
postgres://$(POSTGRES_USER):$(POSTGRES_PASSWORD)@{{ include "appflowy.postgresql.host" . }}:{{ include "appflowy.postgresql.port" . }}/{{ include "appflowy.postgresql.database" . }}?search_path=auth
{{- end }}

{{/*
=============================================================================
Redis Connection Helpers
=============================================================================
*/}}

{{/*
Redis host
*/}}
{{- define "appflowy.redis.host" -}}
{{- if .Values.global.redis.host }}
{{- .Values.global.redis.host }}
{{- else if .Values.redis.enabled }}
{{- printf "%s-redis-master" .Release.Name }}
{{- else }}
{{- fail "Redis host must be specified when redis.enabled is false" }}
{{- end }}
{{- end }}

{{/*
Redis port
*/}}
{{- define "appflowy.redis.port" -}}
{{- .Values.global.redis.port | default 6379 }}
{{- end }}

{{/*
Redis URL
*/}}
{{- define "appflowy.redis.url" -}}
{{- if eq (include "appflowy.redis.authEnabled" .) "true" -}}
redis://:$(REDIS_PASSWORD)@{{ include "appflowy.redis.host" . }}:{{ include "appflowy.redis.port" . }}
{{- else -}}
redis://{{ include "appflowy.redis.host" . }}:{{ include "appflowy.redis.port" . }}
{{- end }}{{- if index .Values "appflowy-backup" "enabled" }}/$(APPFLOWY_ACTIVE_REDIS_DATABASE){{- end }}
{{- end }}

{{/*
Redis password auth enabled
*/}}
{{- define "appflowy.redis.authEnabled" -}}
{{- if .Values.global.redis.existingSecret -}}
true
{{- else if and .Values.redis.enabled .Values.redis.auth.enabled -}}
true
{{- else if .Values.global.redis.password -}}
true
{{- else -}}
false
{{- end }}
{{- end }}

{{/*
Redis password secret name
*/}}
{{- define "appflowy.redis.secretName" -}}
{{- if .Values.global.redis.existingSecret -}}
{{- .Values.global.redis.existingSecret -}}
{{- else if and .Values.redis.enabled .Values.redis.auth.enabled -}}
{{- if .Values.redis.auth.existingSecret -}}
{{- .Values.redis.auth.existingSecret -}}
{{- else -}}
{{- printf "%s-redis" .Release.Name -}}
{{- end -}}
{{- else -}}
{{- printf "%s-redis-secret" (include "appflowy.fullname" .) -}}
{{- end }}
{{- end }}

{{/*
Redis password secret key
*/}}
{{- define "appflowy.redis.secretKey" -}}
{{- if .Values.global.redis.existingSecret -}}
{{- .Values.global.redis.secretKeys.password | default "redis-password" -}}
{{- else if and .Values.redis.enabled .Values.redis.auth.enabled -}}
{{- if .Values.redis.auth.existingSecret -}}
{{- .Values.redis.auth.existingSecretPasswordKey | default "redis-password" -}}
{{- else -}}
redis-password
{{- end -}}
{{- else -}}
{{- .Values.global.redis.secretKeys.password | default "redis-password" -}}
{{- end }}
{{- end }}

{{/*
=============================================================================
S3/MinIO Connection Helpers
=============================================================================
*/}}

{{/*
S3/MinIO host
*/}}
{{- define "appflowy.s3.host" -}}
{{- if .Values.global.s3.endpoint }}
{{- .Values.global.s3.endpoint }}
{{- else if .Values.minio.enabled }}
{{- printf "%s-minio" .Release.Name }}
{{- else }}
{{- fail "S3 endpoint must be specified when minio.enabled is false" }}
{{- end }}
{{- end }}

{{/*
S3/MinIO endpoint URL
*/}}
{{- define "appflowy.s3.endpoint" -}}
{{- $host := include "appflowy.s3.host" . -}}
{{- $port := .Values.global.s3.port | default 9000 -}}
{{- if or (hasPrefix "http://" $host) (hasPrefix "https://" $host) -}}
{{ $host }}:{{ $port }}
{{- else -}}
http://{{ $host }}:{{ $port }}
{{- end -}}
{{- end }}

{{/*
S3/MinIO bucket
*/}}
{{- define "appflowy.s3.bucket" -}}
{{- .Values.global.s3.bucket | default "appflowy" }}
{{- end }}

{{/*
S3/MinIO region
*/}}
{{- define "appflowy.s3.region" -}}
{{- .Values.global.s3.region | default "us-east-1" }}
{{- end }}

{{/*
S3/MinIO secret name
*/}}
{{- define "appflowy.s3.secretName" -}}
{{- if .Values.global.s3.existingSecret }}
{{- .Values.global.s3.existingSecret }}
{{- else if .Values.minio.enabled }}
{{- printf "%s-minio" .Release.Name }}
{{- else }}
{{- printf "%s-s3-secret" (include "appflowy.fullname" .) }}
{{- end }}
{{- end }}

{{/*
=============================================================================
JWT Helpers
=============================================================================
*/}}

{{/*
JWT secret name
*/}}
{{- define "appflowy.jwt.secretName" -}}
{{- if .Values.global.jwt.existingSecret }}
{{- .Values.global.jwt.existingSecret }}
{{- else }}
{{- printf "%s-jwt-secret" (include "appflowy.fullname" .) }}
{{- end }}
{{- end }}

{{/*
JWT secret key
*/}}
{{- define "appflowy.jwt.secretKey" -}}
{{- .Values.global.jwt.secretKey | default "jwt-secret" }}
{{- end }}

{{- define "appflowy.jwt.audience" -}}
{{- $audience := .Values.global.jwt.audience | default "" | toString -}}
{{- if or (contains "," $audience) (ne $audience (trim $audience)) (eq $audience `""`) -}}
{{- fail "global.jwt.audience must be empty or a single audience without commas or surrounding whitespace" -}}
{{- end -}}
{{- $audience -}}
{{- end -}}

{{- define "appflowy.mcp.gotrueExpectedAudiences" -}}
{{- $expected := include "appflowy.jwt.audience" . | default `""` -}}
{{- $override := index .Values "appflowy-mcp" "config" "gotrueExpectedAudiences" | default "" | trim -}}
{{- if and .Values.gotrue.enabled $override -}}
{{- $matches := eq $override $expected -}}
{{- if ne $expected `""` -}}
{{- $matches = has $expected (regexSplit "[[:space:]]*,[[:space:]]*" $override -1) -}}
{{- end -}}
{{- if not $matches -}}
{{- fail "appflowy-mcp.config.gotrueExpectedAudiences must accept global.jwt.audience when GoTrue is bundled" -}}
{{- end -}}
{{- end -}}
{{- default $expected $override -}}
{{- end -}}

{{/*
=============================================================================
URL Helpers
=============================================================================
*/}}

{{/*
Base URL
*/}}
{{- define "appflowy.baseUrl" -}}
{{ .Values.global.scheme }}://{{ .Values.global.domain }}
{{- end }}

{{- define "appflowy.webUrl" -}}
{{- default (include "appflowy.baseUrl" .) .Values.global.webUrl -}}
{{- end }}

{{/* MCP uses a browser origin, while the Web URL may include a path. */}}
{{- define "appflowy.mcp.corsOrigins" -}}
{{- $configured := index .Values "appflowy-mcp" "config" "corsAllowedOrigins" -}}
{{- if trimAll " ,\t\r\n" $configured -}}
{{- $configured -}}
{{- else -}}
{{- $url := urlParse (include "appflowy.webUrl" .) -}}
{{- if or (not (has $url.scheme (list "http" "https"))) (empty $url.host) (not (empty $url.userinfo)) (regexMatch "[[:space:]\\\\]" $url.host) -}}
{{- fail "global.webUrl must be an HTTP(S) URL with a host and no credentials for MCP CORS" -}}
{{- end -}}
{{- $host := lower $url.host -}}
{{- if not (regexMatch "^([a-z0-9._-]+|\\[[0-9a-f:]+\\])(:[0-9]+)?$" $host) -}}
{{- fail "MCP CORS needs an ASCII/punycode hostname or an IPv6 address; set an explicit corsAllowedOrigins for other browser origins" -}}
{{- end -}}
{{- $port := trimPrefix ":" (regexFind ":[0-9]+$" $host) -}}
{{- if and $port (or (lt (int $port) 1) (gt (int $port) 65535)) -}}
{{- fail "global.webUrl has an invalid port for MCP CORS" -}}
{{- end -}}
{{- $host = trimSuffix (ternary ":443" ":80" (eq $url.scheme "https")) $host -}}
{{- printf "%s://%s" $url.scheme $host -}}
{{- end -}}
{{- end }}

{{/*
WebSocket URL
*/}}
{{- define "appflowy.websocketUrl" -}}
{{ .Values.global.wsScheme }}://{{ .Values.global.domain }}/ws/v2
{{- end }}

{{/*
GoTrue external URL
*/}}
{{- define "appflowy.gotrue.externalUrl" -}}
{{ include "appflowy.baseUrl" . }}/gotrue
{{- end }}

{{/*
Delegated row access has no switch: giving any of its GoTrue settings a value turns it on.
*/}}
{{- define "appflowy.gotrue.tokenExchangeConfigured" -}}
{{- with .Values.gotrue.config.tokenExchange -}}
{{- if or .tenantId .provider .signingKeys .clients -}}true{{- end -}}
{{- end -}}
{{- end }}

{{/*
GoTrue internal URL (service-to-service)
*/}}
{{- define "appflowy.gotrue.internalUrl" -}}
http://{{ include "appflowy.fullname" . }}-gotrue:{{ .Values.gotrue.service.port | default 9999 }}
{{- end }}

{{/*
AppFlowy Cloud internal URL
*/}}
{{- define "appflowy.cloud.internalUrl" -}}
http://{{ include "appflowy.fullname" . }}-cloud:{{ index .Values "appflowy-cloud" "service" "port" | default 8000 }}
{{- end }}

{{/*
AppFlowy AI internal URL
*/}}
{{- define "appflowy.ai.internalUrl" -}}
http://{{ include "appflowy.fullname" . }}-ai:{{ index .Values "appflowy-ai" "service" "port" | default 5001 }}
{{- end }}

{{/* Older releases have no global.ai map when upgrading with --reuse-values. */}}
{{- define "appflowy.presentationConcurrency.env" -}}
{{- $limit := dig "ai" "presentationMaxConcurrentJobs" 4 .Values.global | toString | trim -}}
{{- if not (regexMatch "^([1-9]|1[0-6])$" $limit) -}}
{{- fail "global.ai.presentationMaxConcurrentJobs must be a whole number from 1 to 16" -}}
{{- end -}}
- name: APPFLOWY_PRESENTATION_MAX_CONCURRENT_JOBS
  value: {{ $limit | quote }}
{{- end }}

{{/*
An MCP public origin from a value, trimmed and without trailing slashes; empty when unset. Fails
the render unless it is an http(s) origin without a path, query, fragment or credentials, the
rules the MCP service (which fails startup) and Cloud (which advertises nothing) apply to
APPFLOWY_MCP_BASE_URL. Takes a dict with "value" and the values "name" for the message.
*/}}
{{- define "appflowy.mcp.origin" -}}
{{- $origin := .value | default "" | toString | trim | trimSuffix "/" -}}
{{- if and $origin (not (regexMatch "^https?://[^/?#@[:space:]]+$" $origin)) -}}
{{- fail (printf "%s must be an http(s) origin without a path such as /mcp" .name) -}}
{{- end -}}
{{- $origin -}}
{{- end }}

{{/*
Public origin of the MCP service, without /mcp, from appflowy-mcp.config.publicBaseUrl: the only
source of the origin that MCP, Cloud's server-info and AppFlowy Web use. AI apps connect to
<origin>/mcp and it is the OAuth issuer, so changing it makes connected AI apps reconnect. The
bundled service defaults to the AppFlowy base URL because the chart routes the MCP paths on
global.domain. With appflowy-mcp.enabled=false it is the origin of an MCP service deployed
outside this chart, and empty when none is configured.
*/}}
{{- define "appflowy.mcp.baseUrl" -}}
{{- $configured := include "appflowy.mcp.origin" (dict "value" (index .Values "appflowy-mcp" "config" "publicBaseUrl") "name" "appflowy-mcp.config.publicBaseUrl") -}}
{{- if $configured -}}
{{- $configured -}}
{{- else if index .Values "appflowy-mcp" "enabled" -}}
{{- include "appflowy.baseUrl" . -}}
{{- end -}}
{{- end }}

{{/*
APPFLOWY_MCP_OAUTH_IP_RATE_LIMIT_PER_MINUTE for Cloud and MCP, or nothing. Empty leaves the
variable unset, so the services' built-in default applies (and Admin reports it as the default).
Any other value is passed as written, 0 included, which MCP refuses at startup.
*/}}
{{- define "appflowy.mcp.oauthIpRateLimit" -}}
{{- $value := index .Values "appflowy-mcp" "config" "oauthIpRateLimitPerMinute" -}}
{{- if not (kindIs "invalid" $value) -}}
{{- toString $value | trim -}}
{{- end -}}
{{- end }}

{{/*
The MCP policy's bootstrap variables, from appflowy-mcp.config. The MCP service and Cloud must
resolve the policy with the same values (Cloud for server-info and the Admin console's MCP page),
so both containers render this one list: the bundled service, and Cloud whenever the chart knows
an MCP origin, including one deployed outside this chart (appflowy-mcp.enabled=false with
config.publicBaseUrl), whose values appflowy-mcp.config must then describe. Whether MCP is on is
not among them: MCP is on by default, and only the Admin console's MCP page turns it off.
*/}}
{{- define "appflowy.mcp.policyEnv" -}}
{{- $config := index .Values "appflowy-mcp" "config" -}}
{{- with include "appflowy.mcp.oauthIpRateLimit" . }}
- name: APPFLOWY_MCP_OAUTH_IP_RATE_LIMIT_PER_MINUTE
  value: {{ . | quote }}
{{- end }}
{{- with $config.allowedEmailDomains }}
- name: APPFLOWY_MCP_ALLOWED_EMAIL_DOMAINS
  value: {{ . | quote }}
{{- end }}
{{- with $config.allowedEmails }}
- name: APPFLOWY_MCP_ALLOWED_EMAILS
  value: {{ . | quote }}
{{- end }}
{{- end }}

{{/*
=============================================================================
Service Name Helpers
=============================================================================
*/}}

{{- define "appflowy.gotrue.fullname" -}}
{{- printf "%s-gotrue" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.cloud.fullname" -}}
{{- printf "%s-cloud" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.worker.fullname" -}}
{{- printf "%s-worker" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.web.fullname" -}}
{{- printf "%s-web" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.admin.fullname" -}}
{{- printf "%s-admin" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.ai.fullname" -}}
{{- printf "%s-ai" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.search.fullname" -}}
{{- printf "%s-search" (include "appflowy.fullname" .) }}
{{- end }}

{{- define "appflowy.mcp.fullname" -}}
{{- printf "%s-mcp" (include "appflowy.fullname" .) }}
{{- end }}

{{/*
=============================================================================
Image Helpers
=============================================================================
*/}}

{{/*
Return the proper image name
*/}}
{{- define "appflowy.image" -}}
{{- $registryName := .Values.global.imageRegistry -}}
{{- $repositoryName := .image.repository -}}
{{- $tag := .image.tag | default "latest" -}}
{{- if .image.digest }}
{{- if $registryName }}{{ $registryName }}/{{ end }}{{ $repositoryName }}@{{ .image.digest }}
{{- else if $registryName }}
{{- printf "%s/%s:%s" $registryName $repositoryName $tag -}}
{{- else }}
{{- printf "%s:%s" $repositoryName $tag -}}
{{- end }}
{{- end }}

{{/* Keep the job and every schema verifier on Cloud's database, including external PostgreSQL. */}}
{{- define "appflowy.migrationDatabase" -}}
- name: POSTGRES_USER
  value: {{ include "appflowy.postgresql.username" . | quote }}
- name: POSTGRES_PASSWORD
  valueFrom:
    secretKeyRef:
      name: {{ include "appflowy.postgresql.secretName" . }}
      key: {{ include "appflowy.postgresql.secretKey" . }}
- name: APPFLOWY_DATABASE_URL
  value: {{ include "appflowy.postgresql.url" . | quote }}
{{- end }}

{{/* An old replica can answer /api/ready during an upgrade. Check the target release too. */}}
{{- define "appflowy.migrationVerifier" -}}
{{- $cloud := index .Values "appflowy-cloud" }}
- name: verify-migrations
  image: {{ include "appflowy.image" (dict "Values" .Values "image" $cloud.image) | quote }}
  imagePullPolicy: {{ $cloud.image.pullPolicy }}
  command: ["/usr/local/bin/appflowy-migrate", "verify"]
  env:
    {{- include "appflowy.migrationDatabase" . | nindent 4 }}
  securityContext:
    {{- toYaml .Values.containerSecurityContext | nindent 4 }}
{{- end }}

{{/* Wait for Cloud's startup migrations before background services start. */}}
{{- define "appflowy.waitForCloud" -}}
initContainers:
  {{- if (default dict (index .Values "appflowy-cloud" "migrationJob")).enabled }}
  {{- include "appflowy.migrationVerifier" . | nindent 2 }}
  {{- end }}
  - name: wait-for-cloud
    image: {{ include "appflowy.image" (dict "Values" .Values "image" .Values.gotrue.image) | quote }}
    command: [sh, -ec]
    args:
      - until curl --fail --silent --max-time 5 {{ include "appflowy.cloud.internalUrl" . }}/api/ready >/dev/null; do sleep 2; done
    securityContext:
      {{- toYaml .Values.containerSecurityContext | nindent 6 }}
{{- end }}

{{/*
Return image pull secrets
*/}}
{{- define "appflowy.imagePullSecrets" -}}
{{- if .Values.global.imagePullSecrets }}
imagePullSecrets:
{{- range .Values.global.imagePullSecrets }}
  - name: {{ . }}
{{- end }}
{{- end }}
{{- end }}

{{/* Backup owns the runtime ConfigMap outside Helm so upgrades retain restored resources. */}}
{{- define "appflowy.backup.fullname" -}}
{{- printf "%s-backup" (include "appflowy.fullname" .) -}}
{{- end -}}
{{- define "appflowy.backup.runtime" -}}
{{- printf "%s-backup-runtime" (include "appflowy.fullname" .) -}}
{{- end -}}
{{- define "appflowy.backup.bucket" -}}
{{- index .Values "appflowy-backup" "artifacts" "bucket" | default (printf "%s-backups" (include "appflowy.s3.bucket" .)) -}}
{{- end -}}
{{- define "appflowy.backup.redisSelection" -}}
{{- if index .Values "appflowy-backup" "enabled" }}
- name: APPFLOWY_ACTIVE_REDIS_DATABASE
  valueFrom:
    configMapKeyRef:
      name: {{ include "appflowy.backup.runtime" . }}
      key: redis-database
{{- end }}
{{- end -}}
{{- define "appflowy.backup.bucketSelection" -}}
{{- if index .Values "appflowy-backup" "enabled" }}
valueFrom:
  configMapKeyRef:
    name: {{ include "appflowy.backup.runtime" . }}
    key: bucket
{{- else }}
value: {{ include "appflowy.s3.bucket" . | quote }}
{{- end }}
{{- end -}}
