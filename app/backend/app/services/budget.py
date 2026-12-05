"""API 요청 한 번의 AI 처리 시간 예산 (decisions #1, PRD 5.5).
모델 로드·대기·재시도·재요청을 모두 이 예산 안에서 한다."""

import time

from app.errors import AppError


class Budget:
    def __init__(self, total_sec: float, step: str):
        self.total_sec = total_sec
        self.step = step
        self._deadline = time.monotonic() + total_sec

    def remaining(self) -> float:
        return self._deadline - time.monotonic()

    def require(self, min_sec: float = 1.0) -> float:
        """남은 시간을 돌려준다. min_sec 보다 적으면 ERR-06."""
        left = self.remaining()
        if left < min_sec:
            raise AppError("ERR-06", self.step, detail=f"budget {self.total_sec}s exhausted")
        return left
