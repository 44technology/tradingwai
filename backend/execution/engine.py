from backend.core.config import Settings


class ExecutionEngine:
    """
    Phase 1 execution skeleton.
    For now, this only logs intended actions.
    Later:
    - Place real orders via exchange REST/WebSocket
    - Implement limit ladder, iceberg, partial fills
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    async def open_position(self, symbol: str, direction: str) -> None:
        # For now, just log the intent. Integrate with real exchange later.
        print(f"[EXECUTION] Open {direction.upper()} on {symbol}")

