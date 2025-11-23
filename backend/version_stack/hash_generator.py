"""
Hash Generator Module

Provides SHA-256 hashing utilities for content provenance.
Handles both text and binary content with normalization.
"""

import hashlib
from typing import Union


def normalize_content(content: Union[str, bytes]) -> bytes:
    """
    Normalize content to bytes for consistent hashing.

    For text content:
    - Encodes to UTF-8
    - Normalizes line endings to \n
    - Strips trailing whitespace

    For binary content:
    - Returns as-is

    Args:
        content: Text string or bytes to normalize

    Returns:
        Normalized bytes suitable for hashing

    Examples:
        >>> normalize_content("Hello World")
        b'Hello World'
        >>> normalize_content(b"\\x00\\x01\\x02")
        b'\\x00\\x01\\x02'
    """
    if isinstance(content, str):
        # Normalize line endings and strip trailing whitespace per line
        normalized_text = '\n'.join(
            line.rstrip() for line in content.replace('\r\n', '\n').split('\n')
        )
        return normalized_text.encode('utf-8')
    elif isinstance(content, bytes):
        return content
    else:
        raise TypeError(
            f"Content must be str or bytes, got {type(content).__name__}"
        )


def generate_hash(content: Union[str, bytes]) -> str:
    """
    Generate SHA-256 hash of content.

    Automatically normalizes content before hashing to ensure
    consistent hashes across different platforms and text formats.

    Args:
        content: Text string or bytes to hash

    Returns:
        Lowercase hexadecimal SHA-256 hash (64 characters)

    Examples:
        >>> generate_hash("Hello World")
        'a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e'
        >>> generate_hash(b"Hello World")
        'a591a6d40bf420404a011733cfb7b190d62c65bf0bcda32b57b277d9ad9f146e'
    """
    normalized = normalize_content(content)
    hash_obj = hashlib.sha256(normalized)
    return hash_obj.hexdigest()


def verify_hash(content: Union[str, bytes], expected_hash: str) -> bool:
    """
    Verify content matches expected hash.

    Args:
        content: Content to verify
        expected_hash: Expected SHA-256 hash (hex string)

    Returns:
        True if content hash matches expected_hash

    Examples:
        >>> verify_hash("test", "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08")
        True
        >>> verify_hash("test", "wrong_hash")
        False
    """
    actual_hash = generate_hash(content)
    return actual_hash.lower() == expected_hash.lower()


def hash_file(file_path: str, chunk_size: int = 8192) -> str:
    """
    Generate SHA-256 hash of a file.

    Reads file in chunks to handle large files efficiently.

    Args:
        file_path: Path to file to hash
        chunk_size: Size of chunks to read (default 8KB)

    Returns:
        Lowercase hexadecimal SHA-256 hash

    Raises:
        FileNotFoundError: If file doesn't exist
        IOError: If file cannot be read
    """
    hash_obj = hashlib.sha256()

    with open(file_path, 'rb') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            hash_obj.update(chunk)

    return hash_obj.hexdigest()
