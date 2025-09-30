import logging
import subprocess
from dataclasses import dataclass
from datetime import datetime
from os import environ, path, remove

from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class PGDumpResult:
    filename: str
    output_path: str
    database: str

    def delete(self):
        remove(self.output_path)


class PGBackup:
    PG_DUMP = 'pg_dump -Fc --no-acl --no-owner -h %s -U %s %s > "%s"'
    PG_RESTORE = (
        "pg_restore -U {username} --clean --if-exists --no-acl --no-owner -v "
        '-j 8 -h {host} -p {port} -d {database_name} "{backup_file_path}"'
    )

    @classmethod
    def dump(cls, filename: str) -> PGDumpResult:
        database = "default"
        database_host = settings.DATABASES[database]["HOST"]
        database_user = settings.DATABASES[database]["USER"]
        database_name = settings.DATABASES[database]["NAME"]
        environ["PGPASSWORD"] = settings.DATABASES[database]["PASSWORD"]
        output_path = path.join(settings.BASE_DIR, filename)
        cmd = cls.PG_DUMP % (database_host, database_user, database_name, output_path)

        try:
            logger.info(f"Starting backup of {database_name} to {output_path}")
            start = datetime.now()
            subprocess.run(
                cmd,
                shell=True,  # nosec
                check=True,  # Raise on failure
                timeout=(5 * 60),  # 5 minutes
                text=True,  # Decode the output
                stderr=subprocess.PIPE,  # Capture stderr
            )
            end = datetime.now()
        except subprocess.TimeoutExpired as error:
            try:
                remove(output_path)
            except FileNotFoundError:
                pass

            logger.error(f"Backup of {database_name} to {output_path} timed out")
            raise error
        except subprocess.CalledProcessError as error:
            try:
                remove(output_path)
            except FileNotFoundError:
                pass

            logger.error(
                "Backup of {} to {} failed with code {}: {}".format(
                    database_name,
                    output_path,
                    error.returncode,
                    error.stderr,
                )
            )
            raise error
        else:
            logger.info(
                "Backup of {} to {} completed in {}".format(
                    database_name,
                    output_path,
                    (end - start),
                )
            )
            return PGDumpResult(filename, str(output_path), database=database_name)

    @classmethod
    def restore(cls, file_path: str):
        database = "default"
        database_host = settings.DATABASES[database]["HOST"]
        database_port = settings.DATABASES[database]["PORT"]
        database_user = settings.DATABASES[database]["USER"]
        database_name = settings.DATABASES[database]["NAME"]

        cmd = cls.PG_RESTORE.format(
            username=database_user,
            host=database_host,
            port=database_port,
            database_name=database_name,
            backup_file_path=file_path,
        )

        try:
            logger.info(f"Restoring {database} from {file_path}")
            start = datetime.now()
            subprocess.run(
                cmd,
                shell=True,  # nosec
                executable="/bin/bash",
                stdout=None,
            )
            end = datetime.now()
        except subprocess.TimeoutExpired as error:
            logger.error(f"Restoring {database} from {file_path} timed out")
            raise error
        except subprocess.CalledProcessError as error:
            logger.error(
                "Restoring {} from {} failed with code {}: {}".format(
                    database,
                    file_path,
                    error.returncode,
                    error.stderr,
                )
            )
            raise error
        else:
            logger.info(
                "Restored {} from {} in {}".format(
                    database,
                    file_path,
                    (end - start),
                )
            )