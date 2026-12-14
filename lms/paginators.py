from rest_framework.pagination import PageNumberPagination


class CourseLessonPagination(PageNumberPagination):
    """
    Класс пагинации для списков курсов и уроков.
    """
    page_size = 5  # Количество элементов на странице по умолчанию
    page_size_query_param = 'page_size'  # Параметр запроса для изменения размера страницы
    max_page_size = 100  # Максимально допустимый размер страницы
