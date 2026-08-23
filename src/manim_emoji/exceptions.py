class EmojiError(Exception):
    """Base exception for manim-emoji."""


class EmojiNotFoundError(EmojiError):
    """Raised when a provider does not contain the requested emoji asset."""


class EmojiDownloadError(EmojiError):
    """Raised when an emoji asset cannot be downloaded."""


class EmojiProviderError(EmojiError):
    """Raised when an emoji provider is missing or invalid."""
