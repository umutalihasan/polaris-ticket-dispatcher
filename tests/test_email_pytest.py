from src.exercises import is_valid_email


def test_positive():
    assert is_valid_email('student+test@example.com')


def test_negative():
    assert not is_valid_email('a..b@example.com')
    assert not is_valid_email('a@@example.com')


def test_boundary():
    domain = 'a' * 63 + '.' + 'b' * 63 + '.' + 'c' * 61
    address = 'x' * 64 + '@' + domain
    assert len(address) == 254
    assert is_valid_email(address)
    assert not is_valid_email(address + 'c')
