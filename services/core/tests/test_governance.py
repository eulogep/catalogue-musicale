from rose_core.governance import Decision, LicenseClaim, SourceInfo, decide

USER = SourceInfo("user_upload", enabled=True, rejected=False)


def test_rejected_source_is_rejected_even_with_licence():
    d, _ = decide(SourceInfo("youtube", False, True), LicenseClaim("CC0-1.0", True, "u", "x"))
    assert d is Decision.REJECT


def test_disabled_source_is_rejected():
    d, _ = decide(SourceInfo("jamendo", False, False), LicenseClaim("CC-BY-4.0", True, "u"))
    assert d is Decision.REJECT


def test_unknown_licence_goes_to_quarantine():
    assert decide(USER, LicenseClaim(None, True, "u"))[0] is Decision.QUARANTINE


def test_unrecognised_licence_goes_to_quarantine():
    assert decide(USER, LicenseClaim("All rights reserved", True, "u", "x"))[0] is Decision.QUARANTINE


def test_no_stream_right_goes_to_quarantine():
    assert decide(USER, LicenseClaim("CC0-1.0", False, "u"))[0] is Decision.QUARANTINE


def test_personal_owned_needs_authorization_reference():
    assert decide(USER, LicenseClaim("personal-owned", True, "u", None))[0] is Decision.QUARANTINE
    assert decide(USER, LicenseClaim("personal-owned", True, "u", "achat Bandcamp 2024-03"))[0] is Decision.PUBLISH


def test_cc0_with_stream_right_is_published():
    assert decide(USER, LicenseClaim("CC0-1.0", True, "u"))[0] is Decision.PUBLISH
