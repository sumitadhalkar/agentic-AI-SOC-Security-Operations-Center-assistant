"""
File: app/security/input_validation.py
Purpose: Boundary validation for anything that reaches a tool call or the
LLM from outside the trust boundary (alert payloads, user-submitted search
queries). Tools should refuse to call an external API with malformed input
rather than trust the caller.
"""
import re

_IP_PATTERN = re.compile(r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$")
_DOMAIN_PATTERN = re.compile(r"^(?=.{1,253}$)([a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,63}$")
_HASH_PATTERN = re.compile(r"^[a-fA-F0-9]{32}$|^[a-fA-F0-9]{40}$|^[a-fA-F0-9]{64}$")  # md5 / sha1 / sha256
_CVE_PATTERN = re.compile(r"^CVE-\d{4}-\d{4,7}$", re.IGNORECASE)


def is_valid_ip(value: str) -> bool:
    match = _IP_PATTERN.match(value.strip())
    if not match:
        return False
    return all(0 <= int(octet) <= 255 for octet in match.groups())


def is_valid_domain(value: str) -> bool:
    return bool(_DOMAIN_PATTERN.match(value.strip()))


def is_valid_file_hash(value: str) -> bool:
    return bool(_HASH_PATTERN.match(value.strip()))


def is_valid_cve_id(value: str) -> bool:
    return bool(_CVE_PATTERN.match(value.strip()))


def clamp_text_length(value: str, max_length: int = 10_000) -> str:
    return value[:max_length]
