"""Lab registrations accept JSON object parameters and return JSON-compatible results."""
REGISTRY = {}

def lab(name):
    def register(function):
        if name in REGISTRY:
            raise ValueError(f"Duplicate lab {name}")
        REGISTRY[name] = function
        return function
    return register
