#!/usr/bin/env python3

import argparse
import datetime
import os
import sys
from typing import TypedDict

from loguru import logger
from sqlalchemy import select

from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion
from utils.helpers.db_storage_helper import DBStorageHelper, Files, Bool, get_session
from utils.misc.settings import settings


db_helper = DBStorageHelper()

BATCH_SIZE = 50
STOP_HOUR = 5


class CleanupResult(TypedDict):
    file_id: int
    file_name: str
    is_public: bool
    user_id: int
    file_path: str
    success: bool
    error: str | None
    timestamp: datetime.datetime


class COSCleanupStats(TypedDict):
    total_processed: int
    total_succeeded: int
    total_failed: int
    direct_bucket_succeeded: int
    direct_bucket_failed: int
    private_bucket_succeeded: int
    private_bucket_failed: int
    batches_processed: int


def get_files_pending_cleanup(limit: int = None) -> list[Files]:
    """Query files that are deleted but not yet cleaned from COS."""
    with get_session() as session:
        stmt = select(Files).filter(
            Files.is_deleted == Bool.TRUE.value,
            Files.cos_cleanup_completed_at.is_(None)
        ).order_by(Files.created_at.asc())

        if limit is not None:
            stmt = stmt.limit(limit)

        results = session.execute(stmt).scalars().all()
        return list(results)


def check_time_limit() -> bool:
    """Check if we've passed the 5 AM time limit."""
    current_time = datetime.datetime.now()
    current_hour = current_time.hour

    if current_hour >= STOP_HOUR:
        logger.warning(f"[TIME LIMIT] Current time is {current_time.hour}:{current_time.minute:02d}, which is past {STOP_HOUR}:00 AM")
        logger.warning("[TIME LIMIT] Stopping cleanup to avoid interference with daytime operations")
        return True
    return False


def delete_cos_file(file: Files, cos_helper: CosStorageHelper, dry_run: bool) -> CleanupResult:
    """Delete a file from COS and return the result."""
    result: CleanupResult = {
        'file_id': file.file_id,
        'file_name': file.file_name,
        'is_public': file.is_public == Bool.TRUE.value,
        'user_id': file.user_id,
        'file_path': file.file_path,
        'success': False,
        'error': None,
        'timestamp': datetime.datetime.now()
    }

    try:
        if file.is_public == Bool.TRUE.value:
            bucket_type = CosStorageType.DIRECT
            logger.info(f"[DIRECT] Deleting file: {file.file_path}")
        else:
            bucket_type = CosStorageType.PRIVATE
            logger.info(f"[PRIVATE] Deleting file: user_id={file.user_id}, file_path={file.file_path}")

        if dry_run:
            logger.info(f"[DRY-RUN] Would delete from {bucket_type.name}: {file.file_path}")
            result['success'] = True
        else:
            cos_helper.delete(
                type=bucket_type,
                userid=file.user_id,
                ainame=None,
                filename=file.file_path
            )
            logger.info(f"[SUCCESS] Deleted {bucket_type.name}: {file.file_path}")
            result['success'] = True

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[ERROR] Failed to delete file_id={file.file_id}, file_path={file.file_path}: {error_msg}")
        result['error'] = error_msg
        result['success'] = False

    return result


def generate_log_summary(results: list[CleanupResult]) -> COSCleanupStats:
    """Generate cleanup statistics from results."""
    stats: COSCleanupStats = {
        'total_processed': len(results),
        'total_succeeded': 0,
        'total_failed': 0,
        'direct_bucket_succeeded': 0,
        'direct_bucket_failed': 0,
        'private_bucket_succeeded': 0,
        'private_bucket_failed': 0,
        'batches_processed': 0
    }

    for result in results:
        if result['success']:
            stats['total_succeeded'] += 1
            if result['is_public']:
                stats['direct_bucket_succeeded'] += 1
            else:
                stats['private_bucket_succeeded'] += 1
        else:
            stats['total_failed'] += 1
            if result['is_public']:
                stats['direct_bucket_failed'] += 1
            else:
                stats['private_bucket_failed'] += 1

    return stats


def print_summary(stats: COSCleanupStats, dry_run: bool, stopped_by_time_limit: bool = False) -> None:
    """Print cleanup summary to console."""
    print("\n" + "="*80)
    print("COS CLEANUP SUMMARY")
    print("="*80)
    print(f"Mode: {'DRY-RUN' if dry_run else 'LIVE'}")
    print(f"Timestamp: {datetime.datetime.now().isoformat()}")
    if stopped_by_time_limit:
        print(f"⚠️  WARNING: Cleanup stopped early due to time limit (>= {STOP_HOUR}:00 AM)")
    print(f"\nTotal files processed: {stats['total_processed']}")
    print(f"Total succeeded: {stats['total_succeeded']}")
    print(f"Total failed: {stats['total_failed']}")
    print(f"\nDIRECT Bucket:")
    print(f"  Succeeded: {stats['direct_bucket_succeeded']}")
    print(f"  Failed: {stats['direct_bucket_failed']}")
    print(f"\nPRIVATE Bucket:")
    print(f"  Succeeded: {stats['private_bucket_succeeded']}")
    print(f"  Failed: {stats['private_bucket_failed']}")
    print("="*80 + "\n")


def cleanup_deleted_files(dry_run: bool = False) -> int:
    """Main function to cleanup deleted files from COS."""
    log_root = settings.paths.log_root
    log_path = os.path.join(log_root, "{time:YYYYMMDD}-cleanup_cos_script.log")

    logger.remove()
    logger.add(
        log_path,
        rotation="00:00",
        level="INFO"
    )

    logger.info(f"Starting COS cleanup at {datetime.datetime.now().isoformat()}")
    logger.info(f"Dry-run mode: {dry_run}")
    logger.info(f"Batch size: {BATCH_SIZE}")
    logger.info(f"Time limit: {STOP_HOUR}:00 AM")

    try:
        cos_helper = CosStorageHelper(region=TencentCloudRegion.AP_BEIJING)
        all_results: list[CleanupResult] = []
        batch_number = 0
        total_processed = 0

        while True:
            if check_time_limit():
                logger.warning("[TIME LIMIT] Stopping cleanup due to time constraint")
                break

            batch_number += 1
            logger.info(f"\n{'='*60}")
            logger.info(f"Processing batch #{batch_number} (max {BATCH_SIZE} files)")
            logger.info(f"{'='*60}")

            files_to_cleanup = get_files_pending_cleanup(limit=BATCH_SIZE)
            logger.info(f"Found {len(files_to_cleanup)} files pending cleanup in this batch")

            if len(files_to_cleanup) == 0:
                logger.info("No more files to cleanup. Exiting.")
                break

            batch_results: list[CleanupResult] = []

            for file in files_to_cleanup:
                if check_time_limit():
                    logger.warning("[TIME LIMIT] Stopping batch due to time constraint")
                    break

                result = delete_cos_file(file, cos_helper, dry_run)
                batch_results.append(result)

                if result['success'] and not dry_run:
                    db_helper.mark_cos_cleanup_completed(file.file_id)

            all_results.extend(batch_results)
            total_processed += len(batch_results)

            logger.info(f"Batch #{batch_number} completed: {len(batch_results)} files processed")
            logger.info(f"Total files processed so far: {total_processed}")

            if len(files_to_cleanup) < BATCH_SIZE:
                logger.info("Processed all pending files (batch size smaller than limit)")
                break

        stats = generate_log_summary(all_results)
        stats['batches_processed'] = batch_number
        stopped_by_time_limit = check_time_limit()

        print_summary(stats, dry_run, stopped_by_time_limit)

        if stopped_by_time_limit:
            logger.warning(f"[TIME LIMIT] Cleanup stopped at {datetime.datetime.now().hour}:{datetime.datetime.now().minute:02d} due to {STOP_HOUR}:00 AM time limit")
            logger.warning(f"[TIME LIMIT] {stats['total_processed']} files processed. Remaining files will be processed in next scheduled run.")
            return 3

        if stats['total_failed'] > 0:
            logger.error(f"Cleanup completed with {stats['total_failed']} failures")
            return 1
        else:
            logger.info("Cleanup completed successfully")
            return 0

    except Exception as e:
        logger.error(f"Fatal error during cleanup: {e}")
        print(f"\nFATAL ERROR: {e}")
        return 2


def main():
    parser = argparse.ArgumentParser(
        description='Cleanup deleted files from COS',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cleanup_deleted_files.py
  python cleanup_deleted_files.py --dry-run

The script processes files in batches of 50 and will automatically stop
before 5:00 AM to avoid interfering with daytime operations.

Exit codes:
  0 - Success
  1 - Completed with some failures
  2 - Fatal error
  3 - Stopped due to time limit (will continue next run)
        """
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Preview deletions without actually deleting files'
    )

    args = parser.parse_args()

    exit_code = cleanup_deleted_files(dry_run=args.dry_run)
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
