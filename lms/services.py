import requests
from django.conf import settings


class YooKassaService:
    """
    Сервис для взаимодействия с API ЮKaссa (тестовый режим).

    Аутентификация: Basic Auth с shop_id:secret_key тестового магазина.
    Все методы возвращают JSON-ответ от API или выбрасывают исключение при ошибке.
    """

    def __init__(self):
        self.shop_id = settings.YOOKASSA_SHOP_ID
        self.secret_key = settings.YOOKASSA_SECRET_KEY
        self.base_url = settings.YOOKASSA_API_BASE_URL
        self.auth = (self.shop_id, self.secret_key)

    def create_product(self, name: str, description: str = '') -> dict:
        """
        Создаёт продукт в ЮKaссa.

        :param name: Название продукта (например, название курса)
        :param description: Описание продукта
        :return: JSON-ответ с данными созданного продукта (включает id)
        """
        url = f'{self.base_url}/products'
        data = {
            'name': name,
            'description': description,
        }
        response = requests.post(url, json=data, auth=self.auth)
        response.raise_for_status()
        return response.json()

    def create_price(self, amount: str, product_id: str, currency: str = 'RUB') -> dict:
        """
        Создаёт цену для продукта в ЮKaссa.

        :param amount: Сумма в формате '12345.67' (рубли.копейки, копеек не более 99)
        :param product_id: ID продукта в ЮKaссa
        :param currency: Валюта (по умолчанию RUB)
        :return: JSON-ответ с данными созданной цены (включает id)
        """
        url = f'{self.base_url}/prices'
        data = {
            'amount': {
                'value': amount,
                'currency': currency,
            },
            'product_id': product_id,
        }
        response = requests.post(url, json=data, auth=self.auth)
        response.raise_for_status()
        return response.json()

    def create_checkout_session(self, price_id: str, success_url: str, customer_email: str = None) -> dict:
        """
        Создаёт сессию Checkout для оплаты в ЮKaссa.

        :param price_id: ID цены в ЮKaссa
        :param success_url: URL перенаправления после успешной оплаты
        :param customer_email: Email покупателя (опционально)
        :return: JSON-ответ с данными сессии (включает id и confirmation_url)
        """
        url = f'{self.base_url}/checkout/sessions'
        data = {
            'price_id': price_id,
            'success_url': success_url,
        }
        if customer_email:
            data['customer_email'] = customer_email
        response = requests.post(url, json=data, auth=self.auth)
        response.raise_for_status()
        return response.json()

    def retrieve_session(self, session_id: str) -> dict:
        """
        Возвращает данные сессии Checkout по её идентификатору (доп. задание).

        :param session_id: ID сессии в ЮKaссa
        :return: JSON-ответ с данными сессии (включает статус)
        """
        url = f'{self.base_url}/checkout/sessions/{session_id}'
        response = requests.get(url, auth=self.auth)
        response.raise_for_status()
        return response.json()
