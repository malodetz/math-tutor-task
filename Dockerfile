# берем образ python с нужной версией
FROM python:3.12.4

# гарантирует работу следующих RUN-команд под root
USER root
RUN groupadd -r user && useradd -r -g user user

WORKDIR /app

COPY --chown=user:user pyproject.toml poetry.lock /app

RUN pip install poetry
RUN poetry config virtualenvs.in-project true
RUN poetry install --no-root

COPY --chown=user:user math_tutor /app/math_tutor

USER user

CMD ["poetry", "run", "python", "-m", "math_tutor.app.run_app"]