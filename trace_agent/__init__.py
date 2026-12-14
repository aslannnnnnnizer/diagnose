"""Evidence-driven investigation, with host-supplied model and trace adapters."""

from .agent import Investigation, ModelOutputError, TraceContractError, investigate
from .contracts import (
    PLUGIN_API_VERSION,
    Case,
    ErrorType,
    Evidence,
    Model,
    TraceIndex,
    TraceRead,
    TraceReader,
    View,
)

__all__ = [
    "PLUGIN_API_VERSION",
    "Case",
    "ErrorType",
    "Evidence",
    "Investigation",
    "Model",
    "ModelOutputError",
    "TraceContractError",
    "TraceIndex",
    "TraceRead",
    "TraceReader",
    "View",
    "investigate",
]
