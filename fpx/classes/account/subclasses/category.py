from operator import attrgetter
from typing import Any, cast

from fpx._parsers import _orders
from fpx.models.account import Game
from fpx.models.lots import CategoryLastLotModified, CategoryLastLot
from fpx.utils import errors as fpx_err


class CategoryManager:
    def __init__(self, account: Any) -> None:
        # account: Account (см. fpx/classes/account/account.py). Оставлен как Any,
        # так как сам класс Account ещё не аннотирован (отдельная задача #20).
        self._account = account

    def get_lowcoster_lot(self, lots: list[CategoryLastLotModified]):
        """
        Находит и возвращает самый дешёвый лот среди списка лотов
        :return: Объект CategoryLastLotModified с инфой о самом дешёвом лоте
        """
        # Если в будующем имя поля, отвечающего за цену лота поменяется, измени здесь ключ в attrgetter, чтобы ничего не сломать
        return min(lots, key=attrgetter("price"))

    async def get_lot_category_last_lot(self, lot_category_id: str | int) -> list[CategoryLastLot]:
        """
        Находит самый дешевый лот в категории по каждому из фильтров.

        Args:
            lot_category_id (int | str): ID категории лота

        Returns:
            List[CategoryLastLot]: Объект, содержащий в себе:
                - category_id (str): ID категории
                - filtration (str): Название фильтра
                - price (float): Цена лота
                - offer_id (str): ID лота
                - owner_username (str): Юзернейм владельца лота
        Raises:
            FpxGetLastCategoryLotError: Ошибка запроса последней категории
        """
        try:
            stage = "запроса данных с FunPay"
            html = await self._account._client.get_lot_category(lot_category_id)
            stage = "парсингa данных"
            data = self._account._parser.parse_category_page(html)
        except Exception as e:
            raise fpx_err.FpxGetLastCategoryLotError(f"При выполнении {stage} произошла ошибка: {e}") from e
        result: list[CategoryLastLot] = []
        for el in data:
            result.append(CategoryLastLot(category_id=str(lot_category_id), **el))
        return result

    async def get_chip_category_last_lot(self, chip_category_id: str | int) -> list[CategoryLastLot]:
        """
        Находит самый дешевый лот краткий в категории по каждому из фильтров.

        Args:
            lot_category_id (int | str): ID категории лота

        Returns:
            List[CategoryLastLot]: Объект, содержащий в себе:
                - category_id (str): ID категории
                - filtration (str): Название фильтра
                - price (float): Цена лота
                - offer_id (str): ID лота
                - owner_username (str): Юзернейм владельца лота
            Raises:
                FpxGetLastCategoryLotError: Ошибка запроса последней категории
        """
        try:
            stage = "запроса данных с FunPay"
            html = await self._account._client.get_chip_category(chip_category_id)
            stage = "парсинга данных"
            data = self._account._parser.parse_category_page(html)
        except Exception as e:
            raise fpx_err.FpxGetLastCategoryLotError(f"При выполнении {stage} произошла ошибка: {e}") from e
        result: list[CategoryLastLot] = []
        for el in data:
            result.append(CategoryLastLot(category_id=str(chip_category_id), **el))
        return result

    async def get_all_categories(self) -> list[Game]:
        """
        Собирает все категории с фанпей.
        Returns:
            list[Game]: Список объектов, в каждой итерации
                содержит в себе:
                - title (GameTitle):
                    Который содержит в себе:
                    - id (int): ID категории
                    - name (str): Название категории

                - subcategories (GameSubCategory):
                    - id (int): ID подкатегории
                    - sub_name (str): Название подкатегории
        Raises:
            FpxRequestError: Ошибка запроса данных
        """
        try:
            html = await self._account._client.get_main_menu()
            data = self._account._parser.parse_all_categories(html)
        except Exception as e:
            raise fpx_err.FpxRequestError(f"При сборе всех категорий произошла ошибка: {e}") from e
        return cast(list[Game], data)

    async def get_cheap_category_last_lot(self, chip_category_id: str | int, filters: list[str]) -> list[CategoryLastLotModified]:
        """
        Находит самый дешевый лот краткий в категории по каждому из фильтров.

        Args:
            lot_category_id (int | str): ID категории лота
            filters: (list[str]): Список строк со всеми фильтрами. Фильтры должны повторяться 1 в 1 как на целовом лоте.

        Returns:
            List[CategoryLastLot]: Объект, содержащий в себе:
                - category_id (str): ID категории
                - filtration (str): Название фильтра
                - price (float): Цена лота
                - offer_id (str): ID лота
                - owner_username (str): Юзернейм владельца лота
            Raises:
                FpxGetLastCategoryLotError: Ошибка запроса последней категории
        """
        # Теперь фильтры реально учитываются
        try:
            stage = "запроса данных с FunPay"
            html = await self._account._client.get_lot_category(chip_category_id)
            stage = "парсинга данных"
            # парсим все лоты из категории
            data = self._account._parser.parse_all_lots_category_page(html)
            # просеиваем по филтрам все полученные лоты
            data = self._account._parser.get_lots_by_filters(data, filters)
            # Перепарсиваем получившиеся лоты в объекты CategoryLastLotModified
            data = self._account._parser.parse_lots(data)
            # Ищем и возвращаем лот с самой низкой ценой
            return self.get_lowcoster_lot(data)
        except Exception as e:
            raise fpx_err.FpxGetLastCategoryLotError(f"При выполнении {stage} произошла ошибка: {e}") from e

    async def get_all_categories(self) -> list[Game]:
        """
        Собирает все категории с фанпей.
        Returns:
            list[Game]: Список объектов, в каждой итерации
                содержит в себе:
                - title (GameTitle):
                    Который содержит в себе:
                    - id (int): ID категории
                    - name (str): Название категории

                - subcategories (GameSubCategory):
                    - id (int): ID подкатегории
                    - sub_name (str): Название подкатегории
        Raises:
            FpxRequestError: Ошибка запроса данных
        """
        try:
            html = await self._account._client.get_main_menu()
            data = self._account._parser.parse_all_categories(html)
        except Exception as e:
            raise fpx_err.FpxRequestError(f"При сборе всех категорий произошла ошибка: {e}") from e
        return cast(list[Game], data)

    async def find_category(self, target: str) -> list[Game]:
        """
        Использует встроенный поиск фанпей,
        ищет категории по совпадениям, допустимы
        довольно критичные погрешности.

        Args:
            target (str): Слово, по которому идет поиск
        Returns:
            list[Game]: Список объектов, в каждой итерации
                содержит в себе:
                - title (GameTitle):
                    Который содержит в себе:
                    - id (int): ID категории
                    - name (str): Название категории

                - subcategories (GameSubCategory):
                    - id (int): ID подкатегории
                    - sub_name (str): Название подкатегории
        Raises:
            FpxRequestError: Ошибка запроса данных

        """
        try:
            html = await self._account._client.find_category(target)
            data = self._account._parser.parse_all_categories(html["html"])
        except Exception as e:
            raise fpx_err.FpxRequestError(f"При сборе всех категорий произошла ошибка: {e}") from e
        return cast(list[Game], data)

        for el in data:
            result.append(CategoryLastLot(category_id=str(lot_category_id), **el))
        return result

    async def get_chip_category_last_lot(self, chip_category_id: str | int) -> list[CategoryLastLot]:
        """
        Находит самый дешевый лот краткий в категории по каждому из фильтров.

        Args:
            lot_category_id (int | str): ID категории лота

        Returns:
            List[CategoryLastLot]: Объект, содержащий в себе:
                - category_id (str): ID категории
                - filtration (str): Название фильтра
                - price (float): Цена лота
                - offer_id (str): ID лота
                - owner_username (str): Юзернейм владельца лота
            Raises:
                FpxGetLastCategoryLotError: Ошибка запроса последней категории
        """
        try:
            stage = "запроса данных с FunPay"
            html = await self._account._client.get_chip_category(chip_category_id)
            stage = "парсинга данных"
            data = self._account._parser.parse_category_page(html)
        except Exception as e:
            raise fpx_err.FpxGetLastCategoryLotError(f"При выполнении {stage} произошла ошибка: {e}") from e
        result: list[CategoryLastLot] = []
        for el in data:
            result.append(CategoryLastLot(category_id=str(chip_category_id), **el))
        return result

    async def get_all_categories(self) -> list[Game]:
        """
        Собирает все категории с фанпей.
        Returns:
            list[Game]: Список объектов, в каждой итерации
                содержит в себе:
                - title (GameTitle):
                    Который содержит в себе:
                    - id (int): ID категории
                    - name (str): Название категории

                - subcategories (GameSubCategory):
                    - id (int): ID подкатегории
                    - sub_name (str): Название подкатегории
        Raises:
            FpxRequestError: Ошибка запроса данных
        """
        try:
            html = await self._account._client.get_main_menu()
            data = self._account._parser.parse_all_categories(html)
        except Exception as e:
            raise fpx_err.FpxRequestError(f"При сборе всех категорий произошла ошибка: {e}") from e
        return cast(list[Game], data)

    async def find_category(self, target: str) -> list[Game]:
        """
        Использует встроенный поиск фанпей,
        ищет категории по совпадениям, допустимы
        довольно критичные погрешности.

        Args:
            target (str): Слово, по которому идет поиск
        Returns:
            list[Game]: Список объектов, в каждой итерации
                содержит в себе:
                - title (GameTitle):
                    Который содержит в себе:
                    - id (int): ID категории
                    - name (str): Название категории

                - subcategories (GameSubCategory):
                    - id (int): ID подкатегории
                    - sub_name (str): Название подкатегории
        Raises:
            FpxRequestError: Ошибка запроса данных

        """
        try:
            html = await self._account._client.find_category(target)
            data = self._account._parser.parse_all_categories(html["html"])
        except Exception as e:
            raise fpx_err.FpxRequestError(f"При сборе всех категорий произошла ошибка: {e}") from e
        return cast(list[Game], data)
