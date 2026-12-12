# Configure S3 storage

[Documentation](README.md)

The default deployment uses the bundled MinIO. Before choosing an external endpoint
or AWS credentials, review the [network requirements](OUTBOUND_CONNECTIONS.md#choose-the-network-before-starting).
An offline installation needs private, reachable storage, including the bucket used for its
installation identity.

AppFlowy keeps uploaded files, imports, exports, and part of the page and database content in one
S3 bucket; the rest is in PostgreSQL. Cloud, Worker, Search, MCP, AI, and Backup all use that
bucket with the same credentials. The default `.env` uses the bundled MinIO, so a new installation
works without changes.

Set the values below in `.env` (copied from [deploy.env](../deploy.env)), then run
`docker compose up -d` to apply them.

## Settings

| Setting | Default | What it does |
| --- | --- | --- |
| `AWS_ACCESS_KEY`, `AWS_SECRET` | `minioadmin` | The access key and secret. Every service receives them as `APPFLOWY_S3_ACCESS_KEY` and `APPFLOWY_S3_SECRET_KEY`. They are also the bundled MinIO's admin login. Leave both empty to use an [AWS IAM role](#aws-s3-with-an-iam-role). |
| `APPFLOWY_S3_USE_MINIO` | `true` | `true` sends requests to `APPFLOWY_S3_MINIO_URL`: the bundled MinIO or another S3-compatible service. `false` uses AWS S3 in `APPFLOWY_S3_REGION`. |
| `APPFLOWY_S3_MINIO_URL` | `http://minio:9000` | The storage address when `APPFLOWY_S3_USE_MINIO=true`. Not used with AWS S3. |
| `APPFLOWY_S3_BUCKET` | `appflowy` | The bucket. At startup, AppFlowy creates it if it doesn't exist and the credentials may create buckets. |
| `APPFLOWY_S3_REGION` | `us-east-1` | The signing region. For AWS S3, the bucket's region. |
| `APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` | `<APPFLOWY_BASE_URL>/minio-api` | The public address that browsers and apps use to reach the storage directly, for example for imports and file uploads in public forms. It replaces `APPFLOWY_S3_MINIO_URL` in the links AppFlowy signs. Required when `APPFLOWY_S3_USE_MINIO=true`: Cloud doesn't start without it, and it must use HTTPS. nginx publishes the bundled MinIO at `/minio-api`. Leave it empty for AWS S3. |

With [Backup](BACKUP.md), archives go to a second, private bucket with the same credentials:
`<APPFLOWY_S3_BUCKET>-backups` unless `APPFLOWY_BACKUP_BUCKET` names another. After a restore,
AppFlowy uses a new bucket named `af-restore-<id>` instead of `APPFLOWY_S3_BUCKET`.

## Choose a setup

### Bundled MinIO (default)

Nothing to change. Before production, replace both `minioadmin` values with a long random key
and secret. They are also the login for MinIO's console, which nginx publishes at `/minio/`.

### AWS S3 with access keys

```dotenv
APPFLOWY_S3_USE_MINIO=false
APPFLOWY_S3_BUCKET=your-bucket
APPFLOWY_S3_REGION=your-bucket-region
APPFLOWY_S3_PRESIGNED_URL_ENDPOINT=
AWS_ACCESS_KEY=your-access-key-id
AWS_SECRET=your-secret-access-key
```

Also add the [CORS rule](#browser-uploads-cors) to the bucket, so that AppFlowy Web can upload
files to it. The bundled MinIO keeps running with these keys as its login, but AppFlowy doesn't
use it.

### AWS S3 with an IAM role

AppFlowy can use the IAM role of the EC2 instance it runs on instead of keys. An IAM role is a set
of AWS permissions that you attach to the instance. AWS gives the instance temporary credentials
for the role and renews them automatically.

1. Attach an IAM role with the [permissions](#permissions) below to the instance.
2. Let the containers reach the role's credentials. They get them from the instance metadata
   service, an address inside AWS that only the instance itself can reach. The service's hop limit
   is how many network steps its answers can travel. Docker adds one step, so raise the limit to 2.
   Instances from Amazon Linux 2023 images usually have 2 already; the EC2 default is 1.

   ```bash
   aws ec2 modify-instance-metadata-options --instance-id <instance-id> --http-put-response-hop-limit 2
   ```

   This also works on instances that allow only IMDSv2 (`http-tokens=required`). IMDSv2 is the
   newer, safer way to use the metadata service: a program must first get a short-lived token.
   AppFlowy always uses IMDSv2, so this needs no extra setup.

3. Add the [CORS rule](#browser-uploads-cors) to the bucket.
4. In `.env`, use the [AWS S3 settings](#aws-s3-with-access-keys) above, but leave both keys empty:

   ```dotenv
   AWS_ACCESS_KEY=
   AWS_SECRET=
   ```

5. Run `docker compose up -d`. The bundled MinIO runs only when both keys are set, so it stops.
   Its `minio_data` volume is kept.

How the services choose their credentials:

- **Both keys set:** they use the keys.
- **Both keys empty:** they use the AWS SDK's default credential chain, which finds the instance's
  role on EC2.
- **Only one key set:** they stop at startup.

On Docker Swarm, MinIO keeps running, because `docker stack` can't evaluate the rule that stops
it. Save this file as `minio-off.yml`, and add `-c minio-off.yml` as the last file of every
`docker stack deploy`:

```yaml
version: '3.8'
services:
  minio:
    deploy:
      replicas: 0
```

### Another S3-compatible service

For an external MinIO or another S3-compatible service, keep `APPFLOWY_S3_USE_MINIO=true` and
point AppFlowy at it:

```dotenv
APPFLOWY_S3_USE_MINIO=true
APPFLOWY_S3_MINIO_URL=https://storage.example.com
APPFLOWY_S3_PRESIGNED_URL_ENDPOINT=https://storage.example.com
APPFLOWY_S3_BUCKET=your-bucket
APPFLOWY_S3_REGION=your-provider-region
AWS_ACCESS_KEY=your-access-key
AWS_SECRET=your-secret-key
```

`APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` is the HTTPS address browsers use to reach the service,
usually the same as `APPFLOWY_S3_MINIO_URL`. AppFlowy sends path-style requests
(`https://storage.example.com/your-bucket/...`). If the service doesn't accept requests from other
sites by default, add a [CORS rule](#browser-uploads-cors). The bundled MinIO keeps running with
these keys as its login, but AppFlowy doesn't use it.

## Browser uploads (CORS)

AppFlowy Web sends some files straight to the storage, for example imports and file uploads in
public forms. When the storage is on another site than AppFlowy, as AWS S3 is, the bucket must
allow these requests from your AppFlowy address (`APPFLOWY_WEB_URL`). Otherwise these uploads
fail in the browser, while the desktop apps still work. The bundled MinIO needs nothing: nginx
serves it on AppFlowy's own address, and MinIO accepts every site by default.

For AWS S3, save this as `cors.json` with your AppFlowy address, then apply it to the bucket:

```json
{
  "CORSRules": [
    {
      "AllowedOrigins": ["https://appflowy.example.com"],
      "AllowedMethods": ["GET", "PUT"],
      "AllowedHeaders": ["*"],
      "ExposeHeaders": ["ETag"]
    }
  ]
}
```

```bash
aws s3api put-bucket-cors --bucket your-bucket --cors-configuration file://cors.json
```

Other services have their own way to set CORS rules.

## Permissions

The key or role needs these permissions on the bucket. Replace `appflowy` with your bucket name.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:ListBucketMultipartUploads", "s3:GetBucketVersioning"],
      "Resource": "arn:aws:s3:::appflowy"
    },
    {
      "Effect": "Allow",
      "Action": [
        "s3:GetObject",
        "s3:PutObject",
        "s3:DeleteObject",
        "s3:AbortMultipartUpload",
        "s3:ListMultipartUploadParts"
      ],
      "Resource": "arn:aws:s3:::appflowy/*"
    }
  ]
}
```

- **Creating the bucket:** add `s3:CreateBucket` only if AppFlowy should create a missing bucket.
  Otherwise, create the bucket beforehand.
- **Public forms:** Cloud reads the bucket's versioning before it accepts file uploads in public
  forms. Without `s3:GetBucketVersioning`, Cloud still starts, but public forms can't accept
  files. On a versioned bucket, Cloud also needs `s3:GetLifecycleConfiguration` and
  `s3:GetBucketObjectLockConfiguration`.
- **Encryption:** if the bucket uses SSE-KMS with your own key, also allow `kms:GenerateDataKey`
  and `kms:Decrypt` on that key.
- **Backup:** its bucket needs its own permissions. See
  [Backup storage](docker-compose.md#storage-and-retention).
- **Restores:** a restore copies the files into a new bucket named `af-restore-<id>` and moves
  AppFlowy to it. To allow restores, add `arn:aws:s3:::af-restore-*` to the first statement and
  `arn:aws:s3:::af-restore-*/*` to the second, and allow `s3:CreateBucket` on
  `arn:aws:s3:::af-restore-*`. After a restore, add the [CORS rule](#browser-uploads-cors) to the
  new bucket.

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| With an IAM role, Cloud, Worker, or MCP stops at startup with a credentials error. | The containers can't reach the role's credentials. Check that the instance has a role and that the hop limit is 2. |
| `InvalidAccessKeyId`, `SignatureDoesNotMatch`, or `AccessDenied` in the logs. | The key or secret is wrong, or the key or role lacks a permission above. |
| `PermanentRedirect` or `AuthorizationHeaderMalformed` in the logs. | `APPFLOWY_S3_REGION` isn't the bucket's region. |
| Cloud, Worker, or MCP stops at startup because it can't build its S3 client. | The bucket doesn't exist and the credentials can't create it, the bucket name is wrong, or the credentials lack `s3:ListBucket`. |
| Cloud doesn't start, and its error names `APPFLOWY_S3_PRESIGNED_URL_ENDPOINT`. | With `APPFLOWY_S3_USE_MINIO=true`, it must be set to an `https://` address. |
| Imports or file uploads in public forms fail in AppFlowy Web, but work in the desktop app. | The bucket has no [CORS rule](#browser-uploads-cors) for your AppFlowy address. |
| Imports or file uploads in public forms fail everywhere, while other files upload. | `APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` isn't an address that browsers and apps can reach. |

The Helm chart has its own storage settings (`global.s3.*`). See its
[README](../helm/appflowy-cloud/README.md).
