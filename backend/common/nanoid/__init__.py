import hashlib
import string
from math import ceil, log
from os import urandom
from typing import NewType

# Create a NanoId type which is used for primary keys
NanoIdType = NewType("NanoIdType", str)


def generate_custom_nanoid(size: int = 8, char_pool: str | None = None) -> NanoIdType:
    """
    Generate a short random url safe id great for public links / urls
    Entropy here -> https://zelark.github.io/nano-id-cc/
    """
    gen_bytes = lambda size: bytearray(urandom(size))
    char_pool = char_pool or string.digits + string.ascii_letters

    char_pool_len = len(char_pool)
    mask = 1
    if char_pool_len > 1:
        mask = (2 << int(log(char_pool_len - 1) / log(2))) - 1
    step = int(ceil(1.6 * mask * size / char_pool_len))

    id = ""
    # Ensure bits generated fit in specified character pool
    while True:
        random_bytes = gen_bytes(step)
        for i in range(step):
            random_byte = random_bytes[i] & mask
            if random_byte < char_pool_len:
                if char_pool[random_byte]:
                    id += char_pool[random_byte]

                    if len(id) == size:
                        return NanoIdType(id)


def generate_stable_nanoid(
    input_string: str, size: int = 8, char_pool: str | None = None
) -> NanoIdType:
    """
    Generate a stable nanoid-like identifier based on any input string.
    The resulting ID will always be the same for the same input string.
    """

    char_pool = char_pool or (string.digits + string.ascii_letters)
    char_pool_len = len(char_pool)

    mask = 1
    if char_pool_len > 1:
        mask = (2 << int(log(char_pool_len - 1) / log(2))) - 1

    step = int(ceil(1.6 * mask * size / char_pool_len))

    # Hash the input string to get a deterministic sequence of bytes
    hash_digest = hashlib.sha256(input_string.encode("utf-8")).digest()
    pseudo_random_source = bytearray(hash_digest)

    index = 0

    def get_random_byte():
        nonlocal index
        b = pseudo_random_source[index % len(pseudo_random_source)]
        index += 1
        return b

    id_chars = []
    while True:
        random_bytes = bytearray(get_random_byte() for _ in range(step))
        for rb in random_bytes:
            rb = rb & mask
            if rb < char_pool_len:
                id_chars.append(char_pool[rb])
                if len(id_chars) == size:
                    # Return as soon as we have the required size
                    return NanoIdType("".join(id_chars))


class NanoId:
    """
    ID used as primary key
    """

    _CHAR_SIZE = 13

    @classmethod
    def gen(cls) -> NanoIdType:
        char_pool = string.digits + string.ascii_letters
        return generate_custom_nanoid(size=cls._CHAR_SIZE, char_pool=char_pool)

    @classmethod
    def gen_stable(cls, input_string: str) -> NanoIdType:
        char_pool = string.digits + string.ascii_letters
        return generate_stable_nanoid(
            input_string, size=cls._CHAR_SIZE, char_pool=char_pool
        )
