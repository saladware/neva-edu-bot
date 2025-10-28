# neva-edu-bot

Телеграм бот для мониторинга и публикации новостей с сайта отдела образования невского района <https://nevarono.spb.ru/> в телеграм .канал.

## Функции

- [x] отправка публикаций с эквивалетным HTML форматированием сообщений
- [x] отправка прикрепленных файлов до 50 МБ
- [x] логирование
- [ ] настраиваемая проверка свежих новостей с экспоненциальным временем ожидания
- [ ] оповещения об изменении новости
- [ ] обработка ошибок
- [ ] покрытие тестами

## Установка и запуск

### 1. Клонировать репозиторий

```sh
git clone https://github.com/saladware/neva-edu-bot
cd neva-edu-bot
```

### 2. Создать файл `.env` с содержимым

```env
NEVA_BOT_TOKEN=тут_ваш_токен
NEVA_CHAT_ID=тут_id_вашего_канала
```

И заменить своими значениями:

- `NEVA_BOT_TOKEN` можно достать у [@BotFather](https://t.me/BotFather)
- `NEVA_CHAT_ID` можно достать у [@username_to_id_bot](http://t.me/@username_to_id_bot)

### 3. Запустить

#### Вариант 1. Через docker

```sh
docker build -t neva-edu-bot
docker run -t neva-edu-bot
```

#### Вариант 2. Через docker compose

```sh
docker compose up
```

#### Вариант 3. Через uv

```sh
uv sync
uv run -m src
```
