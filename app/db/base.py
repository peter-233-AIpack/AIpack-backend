from sqlalchemy import BigInteger, Integer, SmallInteger
from sqlalchemy.dialects.mysql import BIGINT as MYSQL_BIGINT
from sqlalchemy.dialects.mysql import TINYINT as MYSQL_TINYINT
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Cross-database portable column types:
# - MySQL: BIGINT UNSIGNED / TINYINT UNSIGNED
# - SQLite (unit/API tests): INTEGER (required for SQLite autoincrement)
BigIntPK = BigInteger().with_variant(MYSQL_BIGINT(unsigned=True), "mysql").with_variant(Integer, "sqlite")
UnsignedBigInt = BigInteger().with_variant(MYSQL_BIGINT(unsigned=True), "mysql")
UnsignedTinyInt = SmallInteger().with_variant(MYSQL_TINYINT(unsigned=True), "mysql")
