from src.models.category import Category, CategoryDirection
from src.repositories.category import CategoryRepository

WEB_CATEGORIES = {
    CategoryDirection.EXPENSE: (
        "Продукты",
        "Кафе",
        "Транспорт",
        "Жильё и ЖКХ",
        "Связь и интернет",
        "Здоровье",
        "Одежда",
        "Для дома",
        "Образование",
        "Спорт",
        "Развлечения",
        "Путешествия",
        "Подарки",
        "Другие расходы",
    ),
    CategoryDirection.INCOME: (
        "Зарплата",
        "Подработка",
        "Стипендия",
        "Премия",
        "Проценты по вкладам",
        "Другие доходы",
    ),
}


class CategoryService:
    """Сервис управления категориями доходов и расходов."""

    def __init__(self, category_repo: CategoryRepository) -> None:
        """Получает абстрактное хранилище категорий."""
        self._repo = category_repo

    def seed_defaults(self, user_id: int) -> None:
        """Инициализирует базовые категории для пользователя."""
        existing = self._repo.get_all_by_user(user_id)
        if not existing:
            self._repo.add(Category(0, user_id, "Продукты", CategoryDirection.EXPENSE))
            self._repo.add(Category(0, user_id, "Кафе", CategoryDirection.EXPENSE))
            self._repo.add(Category(0, user_id, "Зарплата", CategoryDirection.INCOME))

    def seed_web_defaults(self, user_id: int) -> None:
        """Добавляет недостающие категории личного кабинета без смены ID."""
        existing = {
            (c.direction, c.name.casefold()) for c in self.get_user_categories(user_id)
        }
        for direction, names in WEB_CATEGORIES.items():
            for name in names:
                if (direction, name.casefold()) not in existing:
                    self._repo.add(Category(0, user_id, name, direction))

    def get_user_categories(self, user_id: int) -> list[Category]:
        """Возвращает все доступные категории пользователя."""
        return self._repo.get_all_by_user(user_id)

    def get_categories_by_direction(
        self, user_id: int, direction: CategoryDirection
    ) -> list[Category]:
        """Возвращает категории пользователя, отфильтрованные по направлению."""
        return [
            cat
            for cat in self._repo.get_all_by_user(user_id)
            if cat.direction == direction
        ]

    def get_by_id(self, category_id: int, user_id: int) -> Category | None:
        """Возвращает категорию владельца, запрещая доступ к чужим данным."""
        category = self._repo.get_by_id(category_id)
        if category is not None and category.user_id != user_id:
            msg = "Доступ к категории запрещен."
            raise PermissionError(msg)
        return category
