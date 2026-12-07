"""Validation shared by HTML checkout and REST API."""
import re

def validate_checkout(data, delivery_options):
    if not hasattr(data, 'get'):
        raise ValueError('Некоректні дані замовлення')
    def field(key):
        value = data.get(key, '')
        if not isinstance(value, str):
            raise ValueError('Некоректні контактні дані')
        return value.strip()
    name, phone = field('contact_name'), field('phone')
    delivery = field('delivery')
    city, address, comment = field('city'), field('address'), field('comment')
    if len(name) < 2 or len(name) > 100 or not any(c.isalpha() for c in name):
        raise ValueError('Вкажіть ім’я та прізвище отримувача')
    if not re.fullmatch(r'\+?[0-9 ()-]+', phone) or not 10 <= len(re.sub(r'\D', '', phone)) <= 15:
        raise ValueError('Вкажіть коректний телефон (10–15 цифр)')
    if delivery not in delivery_options:
        raise ValueError('Оберіть спосіб доставки')
    if delivery != 'Самовивіз':
        if len(city) < 2 or not any(c.isalpha() for c in city):
            raise ValueError('Вкажіть місто доставки')
        if len(address) < 5 or not any(c.isalpha() for c in address) or not any(c.isdigit() for c in address):
            raise ValueError('Вкажіть вулицю та номер будинку')
    else:
        city = address = ''
    if len(city)>100 or len(address)>250 or len(comment)>500:
        raise ValueError('Перевищено допустиму довжину поля')
    return name, phone, delivery, city, address, comment
