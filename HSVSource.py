from typing import Optional, Tuple

class HSVSource():
    def is_running(self) -> bool:
        raise NotImplementedError()

    def get_hsv(self) -> Optional[Tuple[float, float, float]]:
        raise NotImplementedError()
