"""Static observations at exact Git objects. Never import the inspected code."""
import ast,re
from .contracts import relative,require,sha
from .runner import git

def explain(repo,commit,path,symbols):
    require(re.fullmatch("[a-f0-9]{40}",commit) and relative(path) and path.endswith(".py"),"pinned Python path")
    raw=git(repo,"show",commit+":"+path)
    require(len(raw)<1024*1024,"file too large")
    tree=ast.parse(raw)
    index={}
    for node in tree.body:
        if isinstance(node,ast.FunctionDef):
            index[node.name]=node
        if isinstance(node,ast.ClassDef):
            for method in node.body:
                if isinstance(method,ast.FunctionDef):
                    index[node.name+"."+method.name]=method
    observed=[]
    for name in symbols:
        require(name in index,"symbol missing at requested SHA")
        fn=index[name]
        observed.append(dict(symbol=name,line=fn.lineno,end=fn.end_lineno,
            calls=sorted({ast.unparse(x.func) for x in ast.walk(fn) if isinstance(x,ast.Call)}),
            failure_or_recovery_lines=sorted(x.lineno for x in ast.walk(fn)
                if isinstance(x,(ast.Raise,ast.ExceptHandler)) or isinstance(x,ast.Constant) and x.value=="fail")))
    return dict(commit=commit,path=path,source_sha256=sha(raw),observed=observed,
                inference="Static call sites only. Dynamic dispatch needs a trace.",
                exercise="Which failed check changes the returned report, and how can you reproduce it?")
