import unittest
from checkout import validate_checkout
from patterns import DELIVERY

class CheckoutTests(unittest.TestCase):
    def setUp(self):
        self.data=dict(contact_name='Іван Петренко',phone='+380671234567',delivery='Кур’єр',city='Львів',address='Шевченка 10')
    def test_valid(self):
        self.assertEqual(validate_checkout(self.data, DELIVERY)[4], 'Шевченка 10')
    def test_missing(self):
        for key in ('contact_name','phone','city','address'):
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_checkout(dict(self.data, **{key:'   '}), DELIVERY)
    def test_pickup(self):
        self.assertEqual(validate_checkout(dict(self.data,delivery='Самовивіз',city='',address=''), DELIVERY)[3:5], ('',''))
    def test_bad_phone(self):
        with self.assertRaises(ValueError): validate_checkout(dict(self.data,phone='123'), DELIVERY)
    def test_express(self):
        with self.assertRaises(ValueError): validate_checkout(dict(self.data,delivery='Експрес',address=''), DELIVERY)
    def test_unknown_delivery(self):
        with self.assertRaises(ValueError): validate_checkout(dict(self.data,delivery='fake'), DELIVERY)
