"""Stable request error codes for the HTTP KG service.

Kept as a ValueError subclass so existing callers and tests that catch
ValueError keep working while the HTTP layer can return a machine-readable
`code` alongside the human-readable `error` message.
"""


class KgRequestError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def invalid_request(message):
    return KgRequestError("invalid_request", message)


def invalid_scope(message):
    return KgRequestError("invalid_scope", message)


def conversation_expired(message="Conversation expired or unknown; start a new conversation"):
    return KgRequestError("conversation_expired", message)


def conversation_scope_mismatch(message="Conversation belongs to another house; start a new conversation"):
    return KgRequestError("conversation_scope_mismatch", message)


def cross_house_reference(message="Question names an object from another house"):
    return KgRequestError("cross_house_reference", message)


def invalid_selection(message="Choice was not one of the pending candidates"):
    return KgRequestError("invalid_selection", message)
