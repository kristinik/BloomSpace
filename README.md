# BloomSpace — варіант 18
Навчальна система мережі салонів квітів. Python 3.10+, Flask, SQLite.

## Запуск у PyCharm / Windows
Відкрити папку BloomSpace, створити інтерпретатор venv, у Terminal виконати:
```
python -m pip install -r requirements.txt
python app.py
```
Відкрити http://127.0.0.1:5000. База створюється автоматично.
Демо адміністратор: admin@bloom.local / Admin123!
Демо клієнт: client@bloom.local / Client123!
Дані та адреси вигадані; паролі лише для локального демонстраційного запуску.

## Архітектура
Flask routes — контролери, Jinja — представлення, SQLite — збереження, patterns.py — бізнес-логіка. GRASP Controller: маршрути; Information Expert: об'єкти розрахунку; Pure Fabrication: DatabaseObserver. SOLID: SRP для класів розрахунку, OCP для декораторів та стратегій, DIP через інтерфейси стратегій. REST: GET /api/bouquets, GET/POST /api/orders, PATCH /api/orders/{id}; авторизація через сесію, для змін заголовок X-CSRF-Token із GET /api/session.

## Захист
Builder — BouquetBuilder.add/build; Decorator — BouquetDecorator.cost/description; Strategy — CardStrategy та DeliveryStrategy; Observer — EventPublisher та DatabaseObserver. Бонуси нараховуються при виконанні замовлення. Сповіщення внутрішні, без SMS. Тарифи демонстраційні.

## GitHub
Створити власний репозиторій, виконати git init, git add ., git commit -m "Initial BloomSpace implementation", додати remote та push. Подальші зміни комітити окремо. Історію власної роботи не підмінено вигаданими комітами.

## Версія 2
24 демонстраційні букети; міграція каталогу для існуючої БД. Ілюстративні фото завантажуються з Unsplash через інтернет, можуть повторюватися та не гарантують точну відповідність складу. Якщо фото недоступне, показується іконка.

## Версія 3.0
Обов’язкові ім’я та телефон, місто й адреса для кур’єра/експресу. Самовивіз не потребує адреси. Контакти зберігаються у замовленні та показуються клієнту й адміністратору. REST POST /api/orders також потребує contact_name, phone, delivery, salon та для доставки city, address; comment необов’язковий. Стару bloom.db можна перенести в нову папку (після резервного копіювання та зупинки сервера): нові колонки додаються автоматично. Старі замовлення можуть не мати контактів.
