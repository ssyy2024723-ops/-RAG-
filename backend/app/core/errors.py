from __future__ import annotations


class ServiceError(Exception):
    def __init__(self, *, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def error_detail(code: str, message: str) -> dict[str, str]:
    return {
        "code": code,
        "message": message,
    }
