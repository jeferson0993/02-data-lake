from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session
from app.models.backup import BackupJob
from app.models.enums import BackupStatus, BackupType
from app.storage.minio_client import MinioClient

logger = logging.getLogger(__name__)

_CHECK_INTERVAL = 3600
_DAILY_HOUR = 2
_WEEKLY_DAY = 0
_WEEKLY_HOUR = 3


async def needs_backup(
    session: AsyncSession,
    backup_type: BackupType,
    since: timedelta,
) -> bool:
    cutoff = datetime.now(UTC) - since
    result = await session.execute(
        select(BackupJob)
        .where(
            BackupJob.type == backup_type,
            BackupJob.status == BackupStatus.completed,
            BackupJob.created_at >= cutoff,
        )
        .limit(1)
    )
    return result.scalar_one_or_none() is None


async def run_backup(job: BackupJob) -> None:
    mc = MinioClient()
    job.status = BackupStatus.running
    job.started_at = datetime.now(UTC)

    total_size = 0
    file_count = 0

    for bucket in settings.layers_buckets:
        if bucket == "archive":
            continue
        try:
            objects = await mc.list_objects(bucket)
            for obj in objects:
                obj_name = obj.get("object_name")
                if not obj_name:
                    continue
                dest = f"backups/{bucket}/{obj_name}"
                await mc.copy_object(
                    source_bucket=bucket,
                    source_object=obj_name,
                    dest_bucket="archive",
                    dest_object=dest,
                )
                file_count += 1
                total_size += obj.get("size") or 0
        except Exception as exc:
            logger.error("Backup failed for bucket '%s': %s", bucket, exc)

    job.status = BackupStatus.completed
    job.total_size = total_size
    job.file_count = file_count
    job.completed_at = datetime.now(UTC)


async def create_and_run_backup(backup_type: BackupType) -> None:
    async with async_session() as session:
        job = BackupJob(
            type=backup_type,
            status=BackupStatus.pending,
            target_path="s3://archive/backups/",
        )
        session.add(job)
        await session.commit()
        await session.refresh(job)

        try:
            await run_backup(job)
        except Exception as exc:
            job.status = BackupStatus.failed
            job.error_message = str(exc)
            job.completed_at = datetime.now(UTC)

        await session.commit()


async def scheduler_loop() -> None:
    logger.info("Backup scheduler started")

    while True:
        now = datetime.now(UTC)

        async with async_session() as session:
            if now.hour == _DAILY_HOUR and await needs_backup(
                session, BackupType.daily, timedelta(hours=25)
            ):
                logger.info("Triggering daily backup")
                await create_and_run_backup(BackupType.daily)

            if (
                now.weekday() == _WEEKLY_DAY
                and now.hour == _WEEKLY_HOUR
                and await needs_backup(session, BackupType.weekly, timedelta(days=8))
            ):
                logger.info("Triggering weekly backup")
                await create_and_run_backup(BackupType.weekly)

        await asyncio.sleep(_CHECK_INTERVAL)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    asyncio.run(scheduler_loop())


if __name__ == "__main__":
    main()
