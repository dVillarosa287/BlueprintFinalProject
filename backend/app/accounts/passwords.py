"""
accounts/passwords.py
---------------------
Turns passwords into "hashes" and checks them later.

Why not just save the password in the file?
If anyone ever sees users.json (a teammate, GitHub, a hacker), they'd
see everyone's real password - and people reuse passwords everywhere.

A hash is a one-way scramble: "hunter2" -> "9f86d08..." and there's no
way to turn it back. To log in, we hash what the user typed and check
if it matches the saved hash.

We also add a random "salt" to each password before hashing, so two
people with the same password still get different hashes.
"""

import hashlib
import hmac
import secrets

# how many times PBKDF2 re-hashes the password. Higher = slower to crack.
ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """
    Makes a hash for a new password. The result is ONE string that holds
    everything we need to check it later:
        "pbkdf2_sha256$<iterations>$<salt>$<hash>"
    """
    salt = secrets.token_hex(16)  # 16 random bytes, different for every user
    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${salt}${hashed.hex()}"


def verify_password(password: str, stored: str) -> bool:
    """
    Checks a login attempt. We pull the salt out of the stored string,
    hash the typed password the same way, and compare.

    hmac.compare_digest() compares in constant time, so an attacker can't
    guess the hash by timing how long the comparison takes.
    """
    try:
        algorithm, iterations, salt, expected = stored.split("$")
    except ValueError:
        return False  # the stored value is broken somehow
    if algorithm != "pbkdf2_sha256":
        return False

    hashed = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations))
    return hmac.compare_digest(hashed.hex(), expected)
