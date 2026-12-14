"""Дополняет справочники существующих веб-профилей."""

from alembic import op

revision = "ca72b540a101"
down_revision = "9ea22d7a56ab"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Добавляет недостающие пары названия и направления для каждого владельца."""
    op.execute(
        """
        INSERT INTO categories (user_id, name, direction)
        SELECT u.id, preset.name, preset.direction
        FROM users AS u
        CROSS JOIN (
            VALUES
                ('Продукты', 'EXPENSE'),
                ('Кафе', 'EXPENSE'),
                ('Транспорт', 'EXPENSE'),
                ('Жильё и ЖКХ', 'EXPENSE'),
                ('Связь и интернет', 'EXPENSE'),
                ('Здоровье', 'EXPENSE'),
                ('Одежда', 'EXPENSE'),
                ('Для дома', 'EXPENSE'),
                ('Образование', 'EXPENSE'),
                ('Спорт', 'EXPENSE'),
                ('Развлечения', 'EXPENSE'),
                ('Путешествия', 'EXPENSE'),
                ('Подарки', 'EXPENSE'),
                ('Другие расходы', 'EXPENSE'),
                ('Зарплата', 'INCOME'),
                ('Подработка', 'INCOME'),
                ('Стипендия', 'INCOME'),
                ('Премия', 'INCOME'),
                ('Проценты по вкладам', 'INCOME'),
                ('Другие доходы', 'INCOME')
        ) AS preset(name, direction)
        WHERE u.email <> 'cli@capitaltracker.local'
          AND NOT EXISTS (
              SELECT 1 FROM categories AS c
              WHERE c.user_id = u.id AND c.direction = preset.direction
                AND lower(c.name) = lower(preset.name)
          )
        """
    )


def downgrade() -> None:
    """Сохраняет категории, поскольку они могут участвовать в истории и лимитах."""
