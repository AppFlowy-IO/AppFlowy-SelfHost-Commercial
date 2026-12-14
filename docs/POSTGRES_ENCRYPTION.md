# Encrypt PostgreSQL storage with Docker Compose

Use this guide to put the bundled PostgreSQL and Redis data directories on an
encrypted Linux filesystem. The [Compose override](../docker-compose.database-storage.yml)
changes two mounts. The host or cloud provider encrypts the disk. No new AppFlowy
images or database credentials are required.

If your existing filesystem already provides encryption for both paths, keep your
current mounts and [verify the storage](#5-verify-the-running-databases).
For a managed database, verify encryption with its provider.

| Service | Directory on the host in this example | Directory in the container |
| --- | --- | --- |
| PostgreSQL | `/srv/encrypted/project-a/postgres` | `/var/lib/postgresql/data` |
| Redis | `/srv/encrypted/project-a/redis` | `/data` |

Follow the [Compose setup](docker-compose.md) through the `.env` step with Compose
2.30 or later. For a new deployment, wait until step 4 to start the containers.
Run the commands in Bash from the project directory on the Docker host. You need
`sudo`, Docker access and `jq`. The examples use a local, rootful Docker daemon,
the bundled PostgreSQL 16 image and standalone Redis with its default snapshot settings.

> **Existing installation?** Keep the original project name, images and `.env` until
> you complete the copy in step 3. Starting PostgreSQL with an empty directory can
> initialize a new cluster. Never run `docker compose down -v` during this migration.

## 1. Prepare encrypted storage

Choose a filesystem with sufficient capacity for both databases and their growth.
Use a different directory for each Compose project. This example uses AWS EBS.

1. In **EC2 → Elastic Block Store → Volumes**, choose **Create volume** in the same
   Availability Zone as the server. Select **Encrypt this volume**.

   ![AWS EBS volume creation with Encrypt this volume selected](../asset/postgres-ebs-encryption.png)

2. Choose a key your deployment can use. The example uses the AWS managed EBS key.
   Create the volume and attach it to the instance.

   <img src="../asset/postgres-ebs-key.png" width="440" alt="AWS KMS key selector showing the default aws/ebs key">

3. Match the volume ID to the Linux device using `lsblk -o NAME,SERIAL,SIZE,FSTYPE,MOUNTPOINTS`.
   On Nitro instances the EBS serial can omit the hyphen in the volume ID.
   [Prepare and mount the volume](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-using-volumes.html)
   at `/srv/encrypted` and configure the mount by filesystem UUID at boot. Only format
   a new, empty device whose identity you have verified.

AWS [cannot encrypt an existing EBS volume in place](https://docs.aws.amazon.com/ebs/latest/userguide/ebs-encryption.html).
Enabling encryption by default leaves existing volumes unchanged.

## 2. Create the directories on the mounted disk

Verify the mount source and your provider's encryption status **before** creating
directories or copying data. The following checks assume `/srv/encrypted` is a
dedicated mount point. Adjust it for your host.

```bash
findmnt -M /srv/encrypted -o SOURCE,TARGET,FSTYPE
```

Keep the underlying mount point empty when the disk is detached. Only run the
following block for a **new** project directory. It stops if the mount is missing
or the project directory already exists.

```bash
(
  set -eu
  mountpoint -q /srv/encrypted
  sudo mkdir -m 0750 /srv/encrypted/project-a
  sudo mkdir -m 0700 /srv/encrypted/project-a/{postgres,redis}
)
```

The override sets `create_host_path: false` for both services. Missing directories
prevent startup. An existing directory on the wrong filesystem can still be used,
so arrange for the disk to mount before the services start.

## 3. Copy existing databases

For a new installation, [go to step 4](#4-enable-the-override).

Take a [backup](BACKUP.md), test a restore and save the current `.env` and Compose
files securely. Schedule downtime. Pause deployment automation and backups, block
incoming traffic and drain pending jobs. Keep the database image versions fixed.
If you use external tablespaces, a separate WAL directory, Redis replication, AOF
or custom paths, plan a migration that covers those locations and settings first.

Stop external writers and record which services are running with
`docker compose ps --services --status running`. The following example stops the
other running services in this Compose project, saves Redis and stops both
databases. [Redis SAVE](https://redis.io/docs/latest/commands/save/) blocks writes
while it runs. Allow enough time for the snapshot and a clean shutdown.

```bash
(
  set -euo pipefail
  mountpoint -q /srv/encrypted
  root=/srv/encrypted/project-a
  for dir in "$root/postgres" "$root/redis"; do
    sudo test -d "$dir"
    contents=$(sudo ls -A "$dir")
    test -z "$contents"
  done
  pg=$(docker compose ps -q postgres)
  rd=$(docker compose ps -q redis)
  test -n "$pg"
  test -n "$rd"
  sudo mkdir -m 0700 "$root/redis-recovery"
  docker compose ps --services --status running |
    awk '$0 != "postgres" && $0 != "redis"' |
    xargs -r docker compose stop -t 90
  test "$(docker exec "$rd" redis-cli --raw SAVE)" = OK
  docker exec "$rd" redis-check-rdb /data/dump.rdb
  docker compose stop -t 90 postgres redis
  for id in "$pg" "$rd"; do
    test "$(docker inspect -f '{{.State.Status}}:{{.State.ExitCode}}' "$id")" = exited:0
  done

  mountpoint -q /srv/encrypted
  sudo docker cp -a "$rd:/data/dump.rdb" "$root/redis-recovery/dump.rdb"
  sudo docker cp -a "$pg:/var/lib/postgresql/data/." "$root/postgres/"
  sudo docker cp -a "$rd:/data/." "$root/redis/"
  sudo test -s "$root/postgres/PG_VERSION"
  sudo test -s "$root/postgres/global/pg_control"
  sudo test -s "$root/redis/dump.rdb"
  sudo cmp "$root/redis-recovery/dump.rdb" "$root/redis/dump.rdb"
)
```

**Stop if any command fails.** Verify the copies and ownership before switching.
Keep the original PostgreSQL volume and the `redis-recovery` snapshot until you
verify the migration. The snapshot shares the new disk, so keep an independent
backup too. Replacing Redis can discard its writable layer. PostgreSQL requires a
[consistent copy of the entire cluster](https://www.postgresql.org/docs/16/backup-file.html).

## 4. Enable the override

In the root `.env`, set `APPFLOWY_DATABASE_STORAGE_ROOT` and append
`:docker-compose.database-storage.yml` to the existing `COMPOSE_FILE` line.
Keep the Backup expression and any local overrides. The example below assumes the
standard template.

```dotenv
APPFLOWY_DATABASE_STORAGE_ROOT=/srv/encrypted/project-a
COMPOSE_FILE=docker-compose.yml${APPFLOWY_BACKUP_PROFILE:+:docker-compose.backup.yml}:docker-compose.database-storage.yml
```

Keep each setting once. If your deployment supplies explicit `-f` arguments,
append `-f docker-compose.database-storage.yml` last on every invocation.

Check the configuration and display just the bind mounts with `jq`. Avoid sharing
the full rendered configuration because it can contain secrets.

```bash
docker compose config --quiet
docker compose config --format json | jq -r '
  .services | (.postgres, .redis) | .volumes[]
  | select(.type == "bind") | "\(.source) -> \(.target)"'
```

![Example Compose validation showing both bind mounts under the project directory](../asset/postgres-compose-mounts.png)

Compare both paths with the table above. For a **new installation**, start the
databases with `docker compose up -d postgres redis`. For an **existing installation**,
verify that the local images still match the running versions before recreating the
two containers with the following command.

```bash
docker compose up -d --no-deps --pull never postgres redis
```

## 5. Verify the running databases

Wait for PostgreSQL to accept connections. Check the actual container mounts and
the backing device for each host directory.

```bash
docker compose exec -T postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
docker compose exec -T redis redis-cli PING
docker inspect --format '{{range .Mounts}}{{println .Source "->" .Destination}}{{end}}' \
  "$(docker compose ps -q postgres)" "$(docker compose ps -q redis)"
sudo findmnt -T /srv/encrypted/project-a/postgres -o SOURCE,TARGET,FSTYPE
sudo findmnt -T /srv/encrypted/project-a/redis -o SOURCE,TARGET,FSTYPE
```

For existing installations with other mounts, substitute the actual source paths.
If Redis has no mount, check Docker's data directory and Redis persistence settings.
Match the backing device to the storage provider's volume record. On AWS, open that
volume's **Encryption** section and check that it reports **Encrypted**.

<img src="../asset/postgres-ebs-verified.png" width="300" alt="AWS EBS volume details reporting Encrypted">

Confirm expected records and Redis state before allowing writes. On a migration,
restart the services you paused with `docker compose start` followed by their service
names. For a new installation, run `docker compose up -d`. Check `docker compose ps`,
sign in and verify a document can be opened, edited and reloaded.

**Rollback.** Before accepting writes, you can stop the new databases, restore the
original Compose settings and PostgreSQL volume, and restore the saved Redis snapshot
before starting Redis. After new writes, reconcile the data before switching back.
Retire unencrypted copies under your retention policy after testing recovery.

Removing a Docker volume does not securely erase the original disk. Verify
backups, snapshots, object storage, search indexes and logs separately. The
override covers only the two database directories and preserves Redis's existing
[persistence settings](docker-compose.md#storage-and-redis).
