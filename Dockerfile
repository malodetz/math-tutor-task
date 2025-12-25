# берем образ python с нужной версией
FROM python:3.12.4

# гарантирует работу следующих RUN-команд под root
USER root

# создает системного пользователя `user`
RUN groupadd -r user && useradd -r -g user user

# создает рабочую директорию /app внутри контейнера
WORKDIR /app

# копирует pyproject и назначает владельцем пользователя `user`
COPY --chown=user:user pyproject.toml README.md /app/

# устанавливает uv для управления зависимостями
RUN pip install uv
# синхронизирует зависимости проекта из pyproject.toml
RUN uv sync

# копирует исходный код из репозитория в рабочую директорию контейнера
COPY --chown=user:user math_tutor /app/math_tutor

# переключаемся на юзера
USER user

# Устанавливаем переменные окружения для кэша uv
ENV UV_CACHE_DIR=/tmp/.uv-cache

# команда, которая выполняется при запуске контейнера
CMD ["uv", "run", "python", "-m", "math_tutor.app.run_app"]