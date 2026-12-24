"""WhatsApp integration: webhook parsing, Meta Cloud API and the local simulator."""

from __future__ import annotations

from ..config import Settings
from .meta import MetaCloudTransport
from .simulator import SimulatorTransport
from .transport import Transport, TransportError, TransportRouter


def build_transport(settings: Settings) -> TransportRouter:
    simulator = SimulatorTransport(settings.media_dir) if settings.simulator_enabled or settings.whatsapp_mode == "simulator" else None
    if settings.whatsapp_mode == "meta":
        primary: Transport = MetaCloudTransport(
            access_token=settings.secret("meta_access_token") or "",
            phone_number_id=settings.meta_phone_number_id or "",
            api_base=settings.meta_api_base,
            graph_version=settings.meta_graph_version,
            media_dir=settings.media_dir,
        )
    else:
        primary = simulator or SimulatorTransport(settings.media_dir)
    return TransportRouter(primary, simulator)


__all__ = ["Transport", "TransportError", "TransportRouter", "build_transport"]
