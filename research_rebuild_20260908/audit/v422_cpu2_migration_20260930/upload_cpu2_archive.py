"""Resume the interrupted archive upload using short SFTP connections."""

import json
from pathlib import Path
import time

import paramiko


archive = Path(__file__).with_name("v422_cpu2_migration.zip")
remote = "D:/OR_Research_Rebuild_20260930/v422_cpu2_migration.zip"
config = paramiko.SSHConfig.from_path(str(Path.home() / ".ssh/config")).lookup("server3112080")
size = archive.stat().st_size
while True:
    with paramiko.SSHClient() as client:
        client.load_system_host_keys()
        client.connect(config["hostname"], port=23565, username=config["user"],
                       key_filename=config.get("identityfile"), timeout=15,
                       auth_timeout=15, banner_timeout=15)
        with client.open_sftp() as sftp:
            sftp.get_channel().settimeout(45)
            offset = sftp.stat(remote).st_size
            if offset == size:
                print(json.dumps({"upload_complete": True, "bytes": size}), flush=True)
                break
            if offset > size:
                raise ValueError("remote upload is larger than the prepared archive")
            with archive.open("rb") as source, sftp.open(remote, "r+b") as destination:
                source.seek(offset)
                destination.seek(offset)
                data = source.read(2 * 1024 * 1024)
                destination.set_pipelined(True)
                destination.write(data)
                destination.flush()
            print(json.dumps({"uploaded_bytes": offset + len(data), "total_bytes": size}), flush=True)
    time.sleep(5)
