from datetime import date, datetime
from decimal import Decimal

from src.models.category import CategoryDirection
from src.models.transaction import Transaction, TransactionType
from src.repositories.account import AccountRepository
from src.repositories.category import CategoryRepository
from src.repositories.transaction import TransactionRepository
from src.services.errors import ResourceNotFoundError
from src.services.money import validate_money


class TransactionService:
    """Сервис регистрации операций, атомарных переводов и отката балансов."""

    def __init__(
        self,
        tx_repo: TransactionRepository,
        account_repo: AccountRepository,
        category_repo: CategoryRepository,
    ) -> None:
        """Получает репозитории одной прикладной транзакции."""
        self._tx_repo = tx_repo
        self._account_repo = account_repo
        self._category_repo = category_repo

    def register_transaction(
        self,
        user_id: int,
        tx_type: TransactionType,
        amount: Decimal,
        account_id: int,
        category_id: int | None = None,
    ) -> Transaction:
        """Регистрирует приход/расход и пересчитывает баланс счета."""
        validate_money(amount, positive=True)

        account = self._account_repo.get_by_id(account_id)
        if account is None:
            raise ResourceNotFoundError("Счёт не найден.")
        if account.user_id != user_id:
            msg = "Указанный счет не существует или принадлежит другому пользователю."
            raise PermissionError(msg)

        if account.is_archived:
            msg = "Нельзя проводить новые операции по архивному счету."
            raise ValueError(msg)

        if category_id is None:
            msg = "Для дохода или расхода необходимо указать категорию."
            raise ValueError(msg)

        category = self._category_repo.get_by_id(category_id)
        if category is None:
            raise ResourceNotFoundError("Категория не найдена.")
        if category.user_id != user_id:
            msg = "Категория не найдена или принадлежит другому пользователю."
            raise PermissionError(msg)

        if (
            tx_type == TransactionType.EXPENSE
            and category.direction != CategoryDirection.EXPENSE
        ):
            msg = "Для операции расхода выбрана категория доходов."
            raise ValueError(msg)

        if (
            tx_type == TransactionType.INCOME
            and category.direction != CategoryDirection.INCOME
        ):
            msg = "Для операции дохода выбрана категория расходов."
            raise ValueError(msg)

        if tx_type == TransactionType.EXPENSE:
            new_balance = account.balance - amount
        elif tx_type == TransactionType.INCOME:
            new_balance = account.balance + amount
        else:
            msg = "Для переводов используйте метод make_transfer."
            raise ValueError(msg)

        self._account_repo.update_balance(account_id, new_balance)

        tx = Transaction(
            id=0,
            user_id=user_id,
            transaction_type=tx_type,
            amount=amount,
            account_id=account_id,
            category_id=category_id,
            timestamp=datetime.now(),
        )
        return self._tx_repo.add(tx)

    def make_transfer(
        self,
        user_id: int,
        from_account_id: int,
        to_account_id: int,
        amount: Decimal,
    ) -> Transaction:
        """Выполняет межбалансовый перевод без изменения совокупного капитала."""
        validate_money(amount, positive=True)

        if from_account_id == to_account_id:
            msg = "Счета списания и зачисления должны различаться."
            raise ValueError(msg)

        source = self._account_repo.get_by_id(from_account_id)
        target = self._account_repo.get_by_id(to_account_id)

        if source is None:
            raise ResourceNotFoundError("Исходный счёт не найден.")
        if source.user_id != user_id:
            msg = "Исходный счет не найден."
            raise PermissionError(msg)

        if target is None:
            raise ResourceNotFoundError("Целевой счёт не найден.")
        if target.user_id != user_id:
            msg = "Целевой счет не найден."
            raise PermissionError(msg)

        if source.is_archived or target.is_archived:
            msg = "Нельзя выполнять новый перевод с участием архивного счета."
            raise ValueError(msg)

        self._account_repo.update_balance(source.id, source.balance - amount)
        self._account_repo.update_balance(target.id, target.balance + amount)

        tx = Transaction(
            id=0,
            user_id=user_id,
            transaction_type=TransactionType.TRANSFER,
            amount=amount,
            account_id=from_account_id,
            category_id=None,
            timestamp=datetime.now(),
            to_account_id=to_account_id,
        )
        return self._tx_repo.add(tx)

    def delete_transaction(self, transaction_id: int, user_id: int) -> None:
        """Удаляет операцию и выполняет компенсационный пересчет сальдо."""
        tx = self._tx_repo.get_by_id(transaction_id)
        if not tx or tx.user_id != user_id:
            msg = "Операция не найдена."
            raise PermissionError(msg)

        account = self._account_repo.get_by_id(tx.account_id)
        if not account:
            msg = "Связанный счет не найден."
            raise ValueError(msg)
        if account.user_id != user_id:
            msg = "Доступ к связанному счету запрещен."
            raise PermissionError(msg)

        if tx.transaction_type == TransactionType.EXPENSE:
            self._account_repo.update_balance(account.id, account.balance + tx.amount)
        elif tx.transaction_type == TransactionType.INCOME:
            self._account_repo.update_balance(account.id, account.balance - tx.amount)
        elif tx.transaction_type == TransactionType.TRANSFER and tx.to_account_id:
            target = self._account_repo.get_by_id(tx.to_account_id)
            if not target:
                msg = "Целевой счет перевода не найден для отката операции."
                raise ValueError(msg)
            if target.user_id != user_id:
                msg = "Доступ к целевому счету запрещен."
                raise PermissionError(msg)
            self._account_repo.update_balance(account.id, account.balance + tx.amount)
            self._account_repo.update_balance(target.id, target.balance - tx.amount)

        self._tx_repo.delete(transaction_id)

    def get_history(
        self,
        user_id: int,
        *,
        date_from: date | None = None,
        date_to: date | None = None,
        account_id: int | None = None,
        category_id: int | None = None,
        tx_type: TransactionType | None = None,
    ) -> list[Transaction]:
        """Возвращает историю операций пользователя с необязательными фильтрами."""
        if date_from is not None and date_to is not None and date_from > date_to:
            raise ValueError("Начальная дата не может быть позже конечной.")

        if account_id is not None:
            account = self._account_repo.get_by_id(account_id)
            if account is None:
                raise ResourceNotFoundError("Счёт не найден.")
            if account.user_id != user_id:
                raise PermissionError(
                    "Счет не найден или принадлежит другому пользователю."
                )

        if category_id is not None:
            category = self._category_repo.get_by_id(category_id)
            if category is None:
                raise ResourceNotFoundError("Категория не найдена.")
            if category.user_id != user_id:
                raise PermissionError(
                    "Категория не найдена или принадлежит другому пользователю."
                )

        transactions = self._tx_repo.get_all_by_user(user_id)

        return [
            tx
            for tx in transactions
            if (date_from is None or tx.timestamp.date() >= date_from)
            and (date_to is None or tx.timestamp.date() <= date_to)
            and (
                account_id is None
                or tx.account_id == account_id
                or tx.to_account_id == account_id
            )
            and (category_id is None or tx.category_id == category_id)
            and (tx_type is None or tx.transaction_type == tx_type)
        ]
