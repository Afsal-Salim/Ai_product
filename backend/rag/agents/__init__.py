"""Database-agent support package for Nexus AI."""

__all__ = [
    "DatabaseAgent",
]


def __getattr__(name):
    if name == "DatabaseAgent":
        from .database_agent.agent import DatabaseAgent

        return DatabaseAgent
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
