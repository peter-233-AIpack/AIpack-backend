# COS Cleanup Script

## Overview

The `cleanup_deleted_files.py` script automatically removes files from Tencent Cloud COS (Cloud Object Storage) that have been soft-deleted from database.

## Features

- **Batch Processing**: Processes files in batches of 50 to avoid overwhelming the system
- **Time Limit**: Automatically stops before 5:00 AM to avoid interfering with daytime operations
- **Efficient Querying**: Uses indexed query to only process files not yet cleaned
- **Dry-run Mode**: Preview deletions without actually deleting files
- **Comprehensive Logging**: Detailed logs to both console and file
- **Error Handling**: Continues processing on individual failures, logs errors
- **Statistics**: Provides summary of cleanup operations by bucket type
- **Idempotent**: Safe to run multiple times, failures are retried on next run

## Database Schema

The `files` table includes:
- `is_deleted`: Soft delete flag (0=active, 1=deleted)
- `cos_cleanup_completed_at`: Timestamp when COS cleanup completed (NULL=pending)
- Index `idx_cos_cleanup`: Optimizes query for pending cleanup files

## Usage

### Basic Usage

```bash
# Run cleanup (live mode)
python scripts/cleanup_deleted_files.py

# Preview without deleting (dry-run mode)
python scripts/cleanup_deleted_files.py --dry-run
```

### Command Line Arguments

- `--dry-run`: Preview deletions without actually deleting files from COS

### Example Output

```
================================================================================
COS CLEANUP SUMMARY
================================================================================
Mode: LIVE
Timestamp: 2026-01-25T10:30:00

Total files processed: 150
Total succeeded: 148
Total failed: 2

DIRECT Bucket:
  Succeeded: 100
  Failed: 1

PRIVATE Bucket:
  Succeeded: 48
  Failed: 1
================================================================================
```

## Batch Processing & Time Limits

### Batch Processing

The script processes files in batches of 50 at a time:

- Each batch fetches up to 50 pending files from the database
- Files are ordered by creation time (oldest first)
- After processing a batch, the script checks the time limit
- If a batch contains fewer than 50 files, the script completes
- If more files remain, a new batch is started

This approach:
- Prevents memory issues with large datasets
- Allows for checkpoint-based processing
- Ensures fair distribution of processing time

### Time Limit

The script automatically stops when the current time reaches or exceeds 5:00 AM:

- Time check is performed before each batch
- Time check is performed during batch processing (between files)
- If time limit is reached:
  - Current batch is stopped mid-processing
  - Unprocessed files remain in the queue (cos_cleanup_completed_at = NULL)
  - A warning is logged with the stop time
  - The script returns exit code 3
  - Remaining files will be processed in the next scheduled run

This ensures:
- No interference with daytime operations (business hours)
- Predictable processing window (2:30 AM - 5:00 AM = 2.5 hours)
- Continuation of work in the next scheduled run
- Safe handling of partial completion

### Exit Codes

- `0`: Success (all pending files processed)
- `1`: Completed with some failures (but all files attempted)
- `2`: Fatal error (unable to continue)
- `3`: Stopped due to time limit (will continue next run)

## Scheduling

### Windows Task Scheduler

1. Open Task Scheduler
2. Create Basic Task
3. Set Trigger: Daily at 2:30 AM
4. Set Action: Start a program
5. Program/script: `python.exe`
6. Add arguments: `scripts\cleanup_deleted_files.py`
7. Start in: `D:\my_files\gitRepo\interview-analysis\backend`
8. Finish

### Linux/Mac Cron

```cron
30 2 * * * cd /path/to/backend && python scripts/cleanup_deleted_files.py >> logs/cleanup.log 2>&1
```

**Note**: With the time limit feature, the script will automatically stop before 5:00 AM even if there are more files to process.

## Logging

Logs are written to:
- **Console**: Real-time progress updates
- **File**: `logs/cleanup_YYYYMMDD.log` with detailed operations

Log format: `YYYY-MM-DD HH:mm:ss | LEVEL | message`

Log retention: 30 days with daily rotation at midnight

## Error Handling

- Individual file deletion failures are logged but don't stop processing
- Failed files remain with `cos_cleanup_completed_at=NULL` for retry on next run
- Time limit violations stop processing and log warnings
- Exit codes indicate different failure modes

## Database Migration

For existing databases, add the new column and index:

```sql
ALTER TABLE files ADD COLUMN cos_cleanup_completed_at DATETIME DEFAULT NULL COMMENT 'COS清理完成时间，NULL表示尚未清理';

CREATE INDEX idx_cos_cleanup ON files(is_deleted, cos_cleanup_completed_at);
```

## How It Works

1. Check current time against 5:00 AM limit
2. Fetch up to 50 pending cleanup files (ordered by creation time)
3. For each file:
   - Check time limit before deletion
   - Determine bucket (DIRECT for public, PRIVATE for private)
   - Delete file from COS
   - On success: Update `cos_cleanup_completed_at = NOW()`
   - On failure: Log error, leave `cos_cleanup_completed_at` as NULL
4. Log batch completion and statistics
5. If more files remain and time allows, start the next batch
6. If time limit is reached: Stop with warning, exit code 3
7. Generate and print summary statistics

## Performance Considerations

### Batch Size

- Default: 50 files per batch
- Configured via `BATCH_SIZE` constant in the script
- Adjust based on:
  - Average file size
  - Network bandwidth
  - COS API rate limits
  - Available processing time window

### Time Window

- Start time: 2:30 AM (configured via Task Scheduler/Cron)
- Stop time: 5:00 AM (hardcoded in the script)
- Available time: 2.5 hours
- Configured via `STOP_HOUR` constant

With batch size 50:
- If each file takes ~1 second to delete: ~50 files per minute
- 2.5 hours = ~7,500 files maximum per run
- Adjust batch size based on your actual file processing speed

## Troubleshooting

### No files found to cleanup

Check if:
- Files are marked as `is_deleted=1`
- `cos_cleanup_completed_at` is NULL (not already cleaned)
- Database connection is working

### Script stops early with time limit warning

This is normal behavior:
- Check logs for `[TIME LIMIT]` warnings
- Remaining files will be processed in the next scheduled run
- Increase `STOP_HOUR` if you need more processing time
- Consider scheduling a second run (e.g., at 1:00 AM)

### Many files remaining after time limit

Options:
- Schedule multiple runs per night (e.g., 12:00 AM, 2:30 AM, 4:00 AM)
- Increase batch size (if the system can handle it)
- Optimize file deletion speed (check network, COS performance)
- Manually run additional cleanup jobs during off-peak hours

### Files not being deleted from COS

Check:
- COS credentials in `.env` file
- Bucket permissions allow delete operations
- Network connectivity to Tencent Cloud
- Error messages in log files

### Database connection errors

Check:
- `.env` file contains MySQL credentials
- Database server is accessible
- User has necessary permissions

## Requirements

- Python 3.11+
- Dependencies: `loguru`, `sqlalchemy`, `qcloud_cos`
- MySQL database with updated `files` table schema
- Tencent Cloud COS with proper credentials

## Security Considerations

- Script requires database write access (to update `cos_cleanup_completed_at`)
- Script requires COS delete permissions
- Logs may contain sensitive file paths - ensure proper log file permissions
- Store credentials in `.env` file, never in code
- Time limit helps prevent unauthorized access during business hours

## Maintenance

- Monitor log files for recurring failures
- Review cleanup summary statistics regularly
- Archive old log files (30-day retention automatic)
- Verify database index performance periodically
- Check time limit warnings - may indicate need for schedule adjustment
- Monitor batch processing time for performance optimization

## Configuration

The script has the following configurable constants:

```python
BATCH_SIZE = 50        # Maximum files per batch
STOP_HOUR = 5          # Hour 
```
