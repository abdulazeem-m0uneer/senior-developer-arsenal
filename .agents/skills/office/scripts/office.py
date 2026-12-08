#!/usr/bin/env python3
"""Open or close the live office of the current project.

`office.py open [--project DIR]` starts the project's server unless one answers, opens the browser and
prints the address. `office.py close [--project DIR]` stops it. Standard library only.
"""
import argparse
import http.client
import os
import shutil
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

import office_store

SERVER = Path(__file__).resolve().parent / "office_server.py"
START_TIMEOUT = 10


def url_of(record):
    return f"http://127.0.0.1:{record['port']}/?token={record['token']}"


def answering(record):
    """The record, when its server still replies with its own token."""
    if not record:
        return None
    try:
        address = f"http://127.0.0.1:{int(record['port'])}/state?token={record['token']}"
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # loopback never goes by proxy
        with opener.open(address, timeout=2):
            return record
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return None


def start(project):
    detach = ({"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP}
              if os.name == "nt" else {"start_new_session": True})
    process = subprocess.Popen([sys.executable, str(SERVER), str(project)], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **detach)
    folder = office_store.office_dir(project)
    deadline = time.time() + START_TIMEOUT
    while time.time() < deadline and process.poll() is None:
        record = office_store.read_server(folder)
        if record and record.get("pid") == process.pid and answering(record):
            return record
        time.sleep(0.05)
    process.kill()
    raise RuntimeError(f"the office server did not start; run: {sys.executable} {SERVER} {project}")


def open_office(project):
    record = answering(office_store.read_server(office_store.office_dir(project))) or start(project)
    url = url_of(record)
    if not webbrowser.open(url):
        print("No browser could be opened. Open the address yourself.")
    return url


def stop(project):
    # no signal is sent: a server exits by itself within seconds once its record is gone
    shutil.rmtree(office_store.office_dir(project), ignore_errors=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Live office of this project's agents.")
    parser.add_argument("command", choices=("open", "close"))
    parser.add_argument("--project", default=os.getcwd())
    args = parser.parse_args(argv)
    project = office_store.project_root(args.project)
    if args.command == "close":
        stop(project)
        print(f"Office closed for {project.name}.")
        return 0
    try:
        print(f"Office for {project.name}: {open_office(project)}")
    except RuntimeError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
