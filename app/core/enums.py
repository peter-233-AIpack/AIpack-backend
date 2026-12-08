from enum import IntEnum, StrEnum


class UserRole(IntEnum):
    ADMIN = 1
    CLIENT = 2


class UserGender(IntEnum):
    UNKNOWN = 0
    MALE = 1
    FEMALE = 2


class FileVisibility(IntEnum):
    PRIVATE = 0
    PUBLIC = 1


class UploadMode(IntEnum):
    SINGLE = 0
    MULTIPART = 1


class UploadStatus(IntEnum):
    UPLOADING = 0
    COMPLETED = 1
    FAILED = 2
    EXPIRED = 3


class BucketType(StrEnum):
    PRIVATE = "private"
    PUBLIC = "public"
    LOGS = "logs"


def visibility_to_bucket_type(visibility: FileVisibility) -> BucketType:
    if visibility == FileVisibility.PUBLIC:
        return BucketType.PUBLIC
    return BucketType.PRIVATE


def bucket_type_to_visibility(bucket_type: BucketType) -> FileVisibility | None:
    if bucket_type == BucketType.PRIVATE:
        return FileVisibility.PRIVATE
    if bucket_type == BucketType.PUBLIC:
        return FileVisibility.PUBLIC
    return None
