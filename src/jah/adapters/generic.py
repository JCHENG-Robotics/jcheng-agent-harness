"""Model-neutral JSON requests with no ability to mint authority."""
from ..contracts import validate,parse,canonical
from ..router import route

def request(data):
    return canonical(route(validate("task",parse(data))))
