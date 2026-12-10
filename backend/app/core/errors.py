class AppError(Exception):
    def __init__(self, code: str, message: str, status: int = 400, retryable: bool = False):
        self.code, self.message, self.status, self.retryable = code, message, status, retryable
        self.run_id: str | None = None
        super().__init__(code)


def model_error(exc: Exception) -> AppError:
    # Never expose provider messages: they can contain credentials or request bodies.
    status = getattr(exc, "status_code", None)
    if status in (401, 403):
        return AppError(
            "MODEL_AUTH_FAILED",
            "Authentication failed. Check your API key and service permissions.",
            502,
        )
    if status == 429:
        return AppError(
            "MODEL_RATE_LIMITED",
            "The model service is rate-limited. Please try again later.",
            502,
            True,
        )
    if status == 404:
        return AppError("MODEL_NOT_FOUND", "The model or API endpoint was not found.", 502)
    if status == 400:
        return AppError(
            "MODEL_UNSUPPORTED",
            "This model does not support the request or selected structured output method.",
            502,
        )
    if isinstance(exc, AppError):
        return exc
    if isinstance(exc, TimeoutError) or "Timeout" in type(exc).__name__:
        return AppError("MODEL_TIMEOUT", "The model request timed out.", 504, True)
    if status and status >= 500:
        return AppError(
            "MODEL_UNAVAILABLE", "The model service is temporarily unavailable.", 502, True
        )
    return AppError(
        "MODEL_OUTPUT_INVALID",
        "Invalid model response or connection failure. Please check the configuration.",
        502,
        True,
    )
