import logging  # Модуль для ведения журнала работы программы
import re  # Модуль для поиска текста по шаблону

import requests  # Библиотека для отправки запросов на сайт
from telegram import ReplyKeyboardMarkup, Update  # Элементы Telegram бота
from telegram.ext import (
    Application,  # Основной объект приложения бота
    CommandHandler,  # Обработчик команд /start, /help
    ContextTypes,  # Тип контекста, который передается в асинхронные функции
    MessageHandler,  # Обработчик обычных текстовых сообщений
    filters,  # Фильтры сообщений
)

# Токен бота от BotFather
TOKEN = "8633610765:AAFZJtUep5yXL7TlLXnk0fX1glx6RTMS4jA"

# Адрес страницы, с которой берется время заката
WEBSITE_URL = "https://world-weather.ru/pogoda/russia/nizhny_novgorod/sunrise/"

# Текст кнопки в боте
BUTTON_TEXT = "Показать время заката"

# Настройка логирования, INFO - программа будет показывать основные сообщения о работе
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

# Отключение лишних сообщений от внутренней библиотеки httpx, иначе в консоль будут постоянно сыпаться запросы к Telegram API
logging.getLogger("httpx").setLevel(logging.WARNING)

# Создание логгера для нашего файла, через него можно удобно выводить ошибки
logger = logging.getLogger(__name__)


# Функция создает клавиатуру с одной кнопкой, эта кнопка будет отображаться пользователю в чате
def get_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        [[BUTTON_TEXT]],  # Список строк кнопок
        resize_keyboard=True,  # Клавиатура подстраивается под размер экрана
        one_time_keyboard=False,  # Клавиатура не исчезает после одного нажатия
    )


# Функция получает время заката с сайта, возвращает строку, например "18:51"
def parse_sunset_time() -> str:
    # Чтобы сайт воспринимал запрос как обычный браузер
    headers = {
        "User-Agent": "Mozilla/5.0"
    }

    # Отправка GET-запроса на сайт, timeout=10 чтобы программа не ждала ответ вечно
    response = requests.get(WEBSITE_URL, headers=headers, timeout=3)

    # Если сайт вернул ошибку, например 404 или 500, произойдет исключение
    response.raise_for_status()

    # Получение HTML-кода страницы в виде строки
    html = response.text

    # Поиск на странице строки "Время захода солнца"
    # После нее ищем время в формате 12:34
    # re.DOTALL позволяет символу "." захватывать и переносы строк тоже
    match = re.search(
        r"Время захода солнца.*?(\d{2}:\d{2})",
        html,
        re.DOTALL,
    )

    # Если совпадение найдено, возвращаем именно найденное время
    if match:
        return match.group(1)

    # Если ничего не нашлось - ошибка
    raise ValueError("Не удалось найти время заката на странице сайта.")


# Функция получает имя пользователя для персонального приветствия
def get_user_name(update: Update) -> str:
    # effective_user содержит информацию о пользователе, который написал боту
    user = update.effective_user

    # Если есть имя, используем его
    if user.first_name:
        return user.first_name

    # Если имени нет, но есть username, используем его
    if user.username:
        return user.username

    # Запасной вариант
    return "гость"


# Обработчик команды /start
async def start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    # context в этой функции не используется
    # Поэтому удаляем ссылку на него, чтобы не было предупреждений
    del context

    # Получаем имя пользователя
    name = get_user_name(update)

    # Формируем текст приветствия
    text = (
        f"Привет, {name}!\n\n"
        "Я бот, который показывает время заката Солнца в Нижнем Новгороде.\n"
        "Нажми кнопку ниже, чтобы получить данные.\n"
        "Для справки используй команду /help."
    )

    # Проверяем, что сообщение действительно существует
    # Иначе reply_text вызвать нельзя
    if update.message:
        await update.message.reply_text(text, reply_markup=get_keyboard())


# Обработчик команды /help
async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    del context

    # Текст справки
    text = (
        "Доступные команды:\n"
        "/start - запуск бота\n"
        "/help - справка\n\n"
        f"Также можно нажать кнопку \"{BUTTON_TEXT}\", "
        "чтобы получить время заката Солнца в Нижнем Новгороде."
    )

    if update.message:
        await update.message.reply_text(text, reply_markup=get_keyboard())


# Функция отправляет пользователю время заката
async def send_sunset(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    del context

    try:
        # Пытаемся получить время заката с сайта
        sunset_time = parse_sunset_time()

        # Формируем сообщение с результатом
        text = (
            "Сегодня время заката Солнца в Нижнем Новгороде: "
            f"{sunset_time}"
        )

    except requests.RequestException:
        # Ошибка, если проблема с сетью или сайтом
        logger.exception("Ошибка сети при получении данных с сайта")
        text = (
            "Не удалось получить данные с сайта.\n"
            "Проверь подключение к интернету и попробуй позже."
        )

    except Exception:
        # Любая другая ошибка, например если изменилась структура страницы
        logger.exception("Ошибка при обработке данных")
        text = (
            "Произошла ошибка при определении времени заката.\n"
            "Попробуй позже."
        )

    # Отправляем пользователю либо результат, либо текст ошибки
    if update.message:
        await update.message.reply_text(text, reply_markup=get_keyboard())


# Обработчик обычных текстовых сообщений, которые не являются командами
async def text_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    # Получаем текст сообщения
    user_text = (update.message.text or "").strip() if update.message else ""

    # Если пользователь нажал нужную кнопку
    if user_text == BUTTON_TEXT:
        await send_sunset(update, context)
    else:
        # Если пришел любой другой текст
        if update.message:
            await update.message.reply_text(
                "Я не понял сообщение.\n"
                "Нажми кнопку \"Показать время заката\" или используй /help.",
                reply_markup=get_keyboard(),
            )


def main() -> None:
    # Создание приложения Telegram-бота с использованием токена
    application = Application.builder().token(TOKEN).build()

    # Обработчик команды /start
    application.add_handler(CommandHandler("start", start_command))

    # Обработчик команды /help
    application.add_handler(CommandHandler("help", help_command))

    # Обработчик обычных текстовых сообщений
    # filters.TEXT - только текст
    # ~filters.COMMAND - исключаем команды
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    print("Бот запущен")

    # Запуск бота в режиме polling, бот постоянно опрашивает Telegram на наличие новых сообщений
    application.run_polling()


if __name__ == "__main__":
    main()