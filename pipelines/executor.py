"""Validated configuration dispatch for pipeline handlers."""


async def execute(name: str, registry: dict, handlers: dict, payload: dict):
    if name not in registry:
        raise KeyError(f"unknown pipeline: {name}")
    handler = handlers.get(name)
    if handler is None:
        raise RuntimeError(f"pipeline has no registered handler: {name}")
    return await handler(registry[name], payload)
