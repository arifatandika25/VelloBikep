from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

from app.database import engine


def migrate_bikes_table() -> None:
    with engine.begin() as connection:
        inspector = inspect(connection)
        columns = {column["name"] for column in inspector.get_columns("bikes")}
        if "name" not in columns:
            connection.execute(
                text("ALTER TABLE bikes ADD COLUMN name VARCHAR(120) NOT NULL DEFAULT ''")
            )
            connection.execute(
                text(
                    "UPDATE bikes SET name = 'Sepeda ' || bike_number "
                    "WHERE name = ''"
                )
            )
        if "status" not in columns:
            connection.execute(
                text(
                    "ALTER TABLE bikes ADD COLUMN status VARCHAR(20) "
                    "NOT NULL DEFAULT 'available'"
                )
            )
        if "gps_code" not in columns:
            connection.execute(text("ALTER TABLE bikes ADD COLUMN gps_code VARCHAR(120)"))
        if "latitude" not in columns:
            connection.execute(text("ALTER TABLE bikes ADD COLUMN latitude FLOAT"))
        if "longitude" not in columns:
            connection.execute(text("ALTER TABLE bikes ADD COLUMN longitude FLOAT"))

        inspector = inspect(connection)
        has_unique_gps_code = any(
            constraint.get("column_names") == ["gps_code"]
            for constraint in inspector.get_unique_constraints("bikes")
        ) or any(
            index.get("unique")
            and index.get("column_names") == ["gps_code"]
            for index in inspector.get_indexes("bikes")
        )
        if not has_unique_gps_code:
            connection.execute(
                text(
                    "CREATE UNIQUE INDEX uq_bikes_gps_code "
                    "ON bikes (gps_code)"
                )
            )

        gps_device_columns = inspect(connection).get_columns("gps_devices")
        if not gps_device_columns:
            return

        gps_column_names = {column["name"] for column in gps_device_columns}
        clear_old_gps_locations = "api_token_hash" not in gps_column_names
        if clear_old_gps_locations:
            connection.execute(
                text("ALTER TABLE gps_devices ADD COLUMN api_token_hash VARCHAR(64)")
            )
            gps_device_columns = inspect(connection).get_columns("gps_devices")

        gps_column_info = {column["name"]: column for column in gps_device_columns}
        latitude_nullable = gps_column_info["latitude"]["nullable"]
        longitude_nullable = gps_column_info["longitude"]["nullable"]
        if not latitude_nullable or not longitude_nullable:
            if connection.dialect.name == "sqlite":
                _make_sqlite_gps_locations_nullable(connection)
            else:
                connection.execute(
                    text(
                        "ALTER TABLE gps_devices ALTER COLUMN latitude DROP NOT NULL"
                    )
                )
                connection.execute(
                    text(
                        "ALTER TABLE gps_devices ALTER COLUMN longitude DROP NOT NULL"
                    )
                )
        if clear_old_gps_locations:
            connection.execute(
                text("UPDATE gps_devices SET latitude = NULL, longitude = NULL")
            )

        connection.execute(
            text(
                "INSERT INTO gps_devices "
                "(gps_code, latitude, longitude, is_active, api_token_hash) "
                "SELECT bikes.gps_code, NULL, NULL, TRUE, NULL "
                "FROM bikes LEFT JOIN gps_devices "
                "ON gps_devices.gps_code = bikes.gps_code "
                "WHERE bikes.gps_code IS NOT NULL "
                "AND gps_devices.id IS NULL"
            )
        )


def _make_sqlite_gps_locations_nullable(connection: Connection) -> None:
    connection.exec_driver_sql(
        "CREATE TABLE gps_devices_migration ("
        "id INTEGER NOT NULL PRIMARY KEY, "
        "gps_code VARCHAR(120) NOT NULL UNIQUE, "
        "latitude FLOAT, "
        "longitude FLOAT, "
        "is_active BOOLEAN NOT NULL, "
        "api_token_hash VARCHAR(64))"
    )
    connection.exec_driver_sql(
        "INSERT INTO gps_devices_migration "
        "(id, gps_code, latitude, longitude, is_active, api_token_hash) "
        "SELECT id, gps_code, latitude, longitude, is_active, api_token_hash "
        "FROM gps_devices"
    )
    connection.exec_driver_sql("DROP TABLE gps_devices")
    connection.exec_driver_sql(
        "ALTER TABLE gps_devices_migration RENAME TO gps_devices"
    )
    connection.exec_driver_sql(
        "CREATE INDEX ix_gps_devices_id ON gps_devices (id)"
    )
    connection.exec_driver_sql(
        "CREATE INDEX ix_gps_devices_gps_code ON gps_devices (gps_code)"
    )
