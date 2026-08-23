#!/usr/bin/env python3

import datetime
import os
import sys

from loguru import logger

from utils.helpers.cos_storage_helper import CosStorageHelper, CosStorageType, TencentCloudRegion
from utils.misc.settings import settings


def main():
    log_root = settings.paths.log_root

    # Calculate previous day
    previous_day = datetime.datetime.now() - datetime.timedelta(days=1)
    date_str = previous_day.strftime('%Y%m%d')

    # Log files to upload
    runtime_log_path = os.path.join(log_root, f'{date_str}-runtime.log')
    cleanup_log_path = os.path.join(log_root, f'{date_str}-cleanup_cos_script.log')

    # Script's own log file (not to be uploaded)
    script_log_path = os.path.join(log_root, 'upload_log_script.log')

    # Set up logging for this script
    logger.remove()
    logger.add(
        script_log_path,
        rotation="00:00",
        level="INFO"
    )

    logger.info(f'Starting log upload script for date: {date_str}')

    try:
        cos_helper = CosStorageHelper(region=TencentCloudRegion.AP_BEIJING)

        files_to_upload = [runtime_log_path, cleanup_log_path]

        for file_path in files_to_upload:
            if os.path.exists(file_path):
                try:
                    # Get filename for COS key (since LOG type uses filename directly)
                    filename = os.path.basename(file_path)
                    cos_helper.store(
                        type=CosStorageType.LOG,
                        userid=None,
                        ainame=None,
                        filename=filename,
                        data_local_path=file_path
                    )
                    logger.info(f'Successfully uploaded {filename} to COS')

                    # Delete local file
                    os.remove(file_path)
                    logger.info(f'Deleted local file: {file_path}')
                except Exception as exc:
                    logger.error(f'Failed to upload {file_path}: {str(exc)}')
            else:
                logger.warning(f'File not found: {file_path}')

        logger.info('Log upload script completed')
        return 0
    except Exception:
        logger.exception('Fatal error during log upload script')
        return 2

if __name__ == '__main__':
    sys.exit(main())
