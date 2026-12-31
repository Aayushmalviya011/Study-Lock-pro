from studylock.recovery import ITERATIONS, generate_recovery_code, hash_code, verify_code


def test_generated_code_verifies():
    code = generate_recovery_code()
    salt, digest = hash_code(code)
    assert verify_code(code, salt, digest)


def test_typing_is_forgiving_about_case_and_dashes():
    code = generate_recovery_code()
    salt, digest = hash_code(code)
    assert verify_code(code.lower().replace("-", ""), salt, digest)


def test_wrong_code_fails():
    salt, digest = hash_code("ABCDE-FGHJK-LMNPQ-RSTUV")
    assert not verify_code("ABCDE-FGHJK-LMNPQ-RSTUW", salt, digest)


def test_stored_digest_does_not_reveal_the_code():
    code = "ABCDE-FGHJK-LMNPQ-RSTUV"
    salt, digest = hash_code(code)
    # The plain code, with dashes or without, must not appear anywhere in what is stored.
    stored = (salt + digest).upper()
    assert "ABCDEFGHJKLMNPQRSTUV" not in stored
    assert code not in stored


def test_same_code_gets_different_salts():
    code = generate_recovery_code()
    assert hash_code(code)[0] != hash_code(code)[0]


def test_uses_strong_key_derivation():
    assert ITERATIONS >= 300_000


def test_empty_code_is_rejected():
    import pytest
    with pytest.raises(ValueError):
        hash_code("   - ")
