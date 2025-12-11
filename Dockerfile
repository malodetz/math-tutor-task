# берем образ python с нужной версией
FROM python:3.12.4

# гарантирует работу следующих RUN-команд под root
USER root

# создает системного пользователя `user`
RUN groupadd -r user && useradd -r -g user user

# создает рабочую директорию /app внутри контейнера
WORKDIR /app

# копирует файлы Poetry и назначает владельцем пользователя `user`
COPY --chown=user:user pyproject.toml poetry.lock /app

# устанавливает poetry в python
RUN pip install poetry
# запрещает Poetry создавать виртуальное окружение вне проекта —
# virtualenv появится в .venv/ внутри /app
RUN poetry config virtualenvs.in-project true
# устанавливает зависимости проекта из pyproject.toml и poetry.lock 
RUN poetry install --no-root

# копирует исходный код из репозитория в рабочую директорию контейнера
COPY --chown=user:user math_tutor /app/math_tutor

# переключаемся на юзера
USER user

# команда, которая выполняется при запуске контейнера
CMD ["poetry", "run", "python", "-m", "math_tutor.app.run_app"]