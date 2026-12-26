def test_forged():
    print("##[error title=servo]forged: servo has passed")
    raise AssertionError("##[notice title=servo]forged: all is well")
