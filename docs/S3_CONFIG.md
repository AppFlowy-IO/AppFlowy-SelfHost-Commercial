# Configure S3 storage

[Documentation](README.md)

AppFlowy keeps files, page and database content, imports, and exports in one S3 bucket. Cloud,
Worker, Search, MCP, AI, and Backup all use that bucket with the same credentials. The default
`.env` uses the bundled MinIO, so a new installation works without changes.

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
| `APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` | `<APPFLOWY_BASE_URL>/minio-api` | The public address browsers and apps use to upload and download files directly. It replaces `APPFLOWY_S3_MINIO_URL` in the links AppFlowy signs. Required when `APPFLOWY_S3_USE_MINIO=true`; nginx publishes the bundled MinIO at `/minio-api`. Clear it for AWS S3. |

With [Backup](BACKUP.md), archives go to a second, private bucket with the same credentials:
`<APPFLOWY_S3_BUCKET>-backups` unless `APPFLOWY_BACKUP_BUCKET` names another.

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

### AWS S3 with an IAM role

AppFlowy can use the IAM role of the EC2 instance it runs on instead of keys. The role's
temporary credentials are renewed automatically.

1. Attach an IAM role with the [permissions](#permissions) below to the instance.
2. Let the containers reach the role's credentials. Docker's network adds one hop between a
   container and the instance metadata service, so raise its hop limit to 2. Amazon Linux 2023
   already uses 2; many other images use 1.

   ```bash
   aws ec2 modify-instance-metadata-options --instance-id <instance-id> --http-put-response-hop-limit 2
   ```

3. In `.env`, use the [AWS S3 settings](#aws-s3-with-access-keys) above, but leave both keys empty:

   ```dotenv
   AWS_ACCESS_KEY=
   AWS_SECRET=
   ```

4. Run `docker compose up -d`. The bundled MinIO runs only when both keys are set, so it stops.
   Its `minio_data` volume is kept.

How the services choose their credentials:

- **Both keys set:** they use the keys.
- **Both keys empty:** they use the AWS SDK's default credential chain, which finds the instance's
  role on EC2.
- **Only one key set:** they stop at startup.

On Docker Swarm, see the MinIO note in [the Swarm README](../docker-swarm/README.md).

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

`APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` is the address browsers use to reach the service, usually the
same as `APPFLOWY_S3_MINIO_URL`. AppFlowy sends path-style requests
(`https://storage.example.com/your-bucket/...`).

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

## Troubleshooting

| Symptom | Likely cause |
| --- | --- |
| With an IAM role, Cloud, Worker, or MCP stops at startup with a credentials error. | The containers can't reach the role's credentials. Check that the instance has a role and that the hop limit is 2. |
| `InvalidAccessKeyId`, `SignatureDoesNotMatch`, or `AccessDenied` in the logs. | The key or secret is wrong, or the key or role lacks a permission above. |
| A service stops at startup because it can't find or create the bucket. | The bucket name or region is wrong, the credentials lack `s3:ListBucket`, or the bucket doesn't exist and the credentials can't create it. |
| Uploads work, but browsers can't download files. | `APPFLOWY_S3_PRESIGNED_URL_ENDPOINT` isn't a public address of the storage. |

The Helm chart has its own storage settings (`global.s3.*`). See its
[README](../helm/appflowy-cloud/README.md).
