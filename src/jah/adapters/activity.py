import ast
from pathlib import Path
import os
import re

def reference():
    cli=Path(os.environ.get("JAH_OPS","."))/"engineering/activity/cli.py"
    task=os.environ.get("JAH_TASK_ID","")
    run=os.environ.get("JAH_RUN_ID","")
    if not (re.fullmatch(r"TASK-[A-Za-z0-9-]+",task) and re.fullmatch(r"run-[A-Za-z0-9-]+",run)):
        return {"status":"unlinked","reason":"missing registry IDs"}
    found=cli.is_file() and any(isinstance(n,ast.FunctionDef) and n.name=="cmd_run_start"
                                for n in ast.parse(cli.read_text()).body)
    return dict(task_id=task,run_id=run,status="declared" if found else "unavailable",
                reason="CLI detected, no implicit sync" if found else "no activity CLI")
