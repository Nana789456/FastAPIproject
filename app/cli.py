import argparse
import getpass
import warnings

from app.models import User
from app.security import hash_password
from app.uow import UnitOfWork


class CreateAdminError(Exception):
    pass


def create_admin(login: str) -> None:
    if not login.strip():
        raise CreateAdminError("Логин не может быть пустым.")

    with warnings.catch_warnings():
        # Без подходящего терминала (например, в CI или Debug Console) getpass
        # может читать пароль открыто. Прерываем ввод вместо показа символов.
        warnings.simplefilter("error", getpass.GetPassWarning)
        password = getpass.getpass("Введите пароль: ")
        confirmation = getpass.getpass("Повторите пароль: ")

    if not password:
        raise CreateAdminError("Пароль не может быть пустым.")
    if password != confirmation:
        raise CreateAdminError("Пароли не совпадают.")
    if len(password.encode("utf-8")) > 72:
        raise CreateAdminError("Пароль не должен превышать 72 байта в UTF-8.")

    with UnitOfWork() as uow:
        if uow.user.get_by_login(login) is not None:
            raise CreateAdminError(f"Логин {login!r} уже занят.")

        role = uow.role.get_by_name("admin")
        if role is None:
            raise CreateAdminError("Роль 'admin' не найдена. Проверьте миграции и таблицу role.")

        user = User(
            login=login,
            hashed_password=hash_password(password),
            role_id=role.id,
        )

        uow.user.add(user)
        uow.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Управление приложением Course Warehouse")
    subparsers = parser.add_subparsers(dest="command", required=True)
    create_admin_parser = subparsers.add_parser("create-admin", help="Создать администратора")
    create_admin_parser.add_argument("--login", required=True, help="Логин администратора")
    args = parser.parse_args()

    if args.command == "create-admin":
        try:
            create_admin(args.login)
        except CreateAdminError as exc:
            parser.exit(1, f"Ошибка: {exc}\n")
        except getpass.GetPassWarning:
            parser.exit(1, "Ошибка: скрытый ввод пароля недоступен. Запустите команду в терминале.\n")
        except (EOFError, KeyboardInterrupt):
            parser.exit(1, "\nВвод пароля отменён.\n")

        print(f"Администратор {args.login!r} создан.")


if __name__ == "__main__":
    main()
