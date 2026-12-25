import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from contextlib import closing
from ledger import execute, local_database, postgres


def run(request):
    if not os.environ.get("PORTFOLIOLENS_DSN"):
        with closing(local_database()) as db:
            return execute(db,request)
    if importlib.util.find_spec("psycopg"):
        return postgres(request)
    driver = Path(os.environ.get("ProgramFiles","C:/Program Files"))/"PostgreSQL/17/pgAdmin 4/python/python.exe"
    if not driver.exists():
        raise ValueError("Install psycopg in the Python environment used by Start.cmd.")
    proc = subprocess.run([str(driver),str(Path(__file__).with_name("ledger.py"))],
                          input=json.dumps(request),text=True,capture_output=True,timeout=20,
                          creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if proc.returncode:
        raise ValueError("PostgreSQL driver failed to start.")
    result = json.loads(proc.stdout)
    if "error" in result:
        raise ValueError(result["error"])
    return result
