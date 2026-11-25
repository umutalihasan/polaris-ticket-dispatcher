import unittest
from decimal import Decimal
from src.exercises import is_valid_email, discount_rate, order_total
from src.text import combine_text


class EmailTests(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(is_valid_email('student+test@example.com'))

    def test_invalid(self):
        for value in ('a@b.c', 'a..b@example.com', '.a@example.com', 'a@-example.com', 'a@example.com\n', None):
            with self.subTest(value=value):
                self.assertFalse(is_valid_email(value))

    def test_length_boundary(self):
        domain = 'a' * 63 + '.' + 'b' * 63 + '.' + 'c' * 61
        self.assertTrue(is_valid_email('x' * 64 + '@' + domain))
        self.assertFalse(is_valid_email('x' * 64 + '@' + domain + 'c'))


class DiscountTests(unittest.TestCase):
    def test_tiers(self):
        for value, expected in [('0','0'), ('999.99','0'), ('1000','0.05'), ('4999.99','0.05'), ('5000','0.10'), ('19999.99','0.10'), ('20000','0.15')]:
            with self.subTest(value=value):
                self.assertEqual(discount_rate(Decimal(value)), Decimal(expected))

    def test_vip(self):
        self.assertEqual(discount_rate(Decimal('999.99'), 'VIP'), Decimal('0.05'))
        self.assertEqual(discount_rate(Decimal('5000'), 'VIP'), Decimal('0.15'))
        self.assertEqual(discount_rate(Decimal('20000'), 'VIP'), Decimal('0.20'))

    def test_invalid(self):
        for value in (Decimal('-1'), Decimal('NaN'), Decimal('Infinity'), 1.5):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    discount_rate(value)
        with self.assertRaises(ValueError):
            discount_rate(Decimal('1000'), 'INVALID')

    def test_integration(self):
        self.assertEqual(order_total(Decimal('5000'), 'VIP'), Decimal('4250.00'))
        self.assertEqual(order_total(Decimal('999.99'), 'VIP'), Decimal('949.99'))


class TextTests(unittest.TestCase):
    def test_combination(self):
        self.assertEqual(combine_text('Payment', 'Duplicate charge'), 'Payment Duplicate charge')
        self.assertEqual(combine_text(None, 'Help'), 'Help')
        self.assertEqual(combine_text(' ', None), '')
        self.assertEqual(combine_text('  A', 'B  '), 'A B')


if __name__ == '__main__':
    unittest.main()
