__all__ = ["NexusChatService"]


def __getattr__(name):
    if name == "NexusChatService":
        from .service import NexusChatService

        return NexusChatService
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
