# Improve Zen Browser

Скрипт для Linux отключает аккаунт Mozilla и Sync, отправку телеметрии, исследования Firefox, экспериментальные изменения Nimbus, Firefox Suggest, рекламные блоки и рекомендации Mozilla. Также задаёт настройки отключения Firefox Relay, промо VPN и Pocket в сборках, где они поддерживаются.

Действует на **все профили и всех пользователей выбранной установки Zen**. Потребуется перезапуск. Скрипт не удаляет данные аккаунта и не меняет файлы профиля напрямую.

## Установка

Скачайте и распакуйте весь репозиторий. Закройте Zen. Выполните в каталоге проекта с Python 3.9 или новее.

```bash
python3 improve-zen-browser.py preview
sudo /usr/bin/python3 -I improve-zen-browser.py install
```

Первая команда показывает итоговые политики без записи. По умолчанию используется каталог Arch Linux `/opt/zen-browser-bin`. Для другой распакованной сборки добавьте к каждой команде `--zen-dir /путь/к/zen` с каталогом файлов `zen` и `application.ini`. Для установки в собственный каталог запускайте без sudo. Flatpak и AppImage с каталогом только для чтения не поддерживаются.

Откройте `about:policies` и `about:addons`. Расширения устанавливаются из локальных файлов при запуске. Их можно отключать. Проверено на Zen 1.26b с новым профилем без сети.

## Что остаётся

Zen использует Gecko. Политики не удаляют код Mozilla и не блокируют домены. Проверка подписей, защитные списки, Remote Settings и обновления расширений могут обращаться к Mozilla. Настройки обновления браузера сохраняются. После обновления пакета Zen проверьте, остались ли политики активны.

## Откат

Закройте Zen и выполните в каталоге проекта

```bash
sudo /usr/bin/python3 -I improve-zen-browser.py restore
```

Скрипт сохраняет первоначальный `distribution/policies.json` в `distribution/improve-zen-browser/original.json`. Если файла не было, откат удаляет созданный файл политик. Повторный запуск сохраняет первую копию. При внешних правках скрипт остановится, чтобы вы могли сравнить текущие политики с копией. Откат не удаляет расширения и их данные из профилей. Ненужные расширения можно удалить через `about:addons`.

## Комплект поставки

Оригинальные подписанные XPI сверяются с SHA-256 в скрипте до записи. Лицензии расширений принадлежат их авторам.

| Расширение | Версия | Лицензия | Исходный код |
| --- | --- | --- | --- |
| [uBlock Origin](https://addons.mozilla.org/firefox/addon/ublock-origin/) | 1.77.4 | GPL-3.0-only | [gorhill/uBlock](https://github.com/gorhill/uBlock) |
| [Decentraleyes](https://addons.mozilla.org/firefox/addon/decentraleyes/) | 3.0.3 | MPL-2.0 | [Decentraleyes](https://git.synz.io/Synzvato/decentraleyes) |
| [I still don't care about cookies](https://addons.mozilla.org/firefox/addon/istilldontcareaboutcookies/) | 1.1.9 | GPL-3.0-only | [OhMyGuus](https://github.com/OhMyGuus/I-Still-Dont-Care-About-Cookies) |
