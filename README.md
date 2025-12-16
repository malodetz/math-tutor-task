# math_tutor
<p align="center">
  <img
    src="https://github.com/user-attachments/assets/5a058f98-69c8-4708-a64b-4caaa7928125"
    alt="Пример интерфейса"
    width="700"
  />
</p>
<p align="center">
  <img
    src="https://github.com/user-attachments/assets/d11932b2-0d24-4d61-b2de-cb07e19e9dff"
    alt="Пример интерфейса"
    width="700"
  />
</p>

# Запуск приложения
Чтобы запустить приложение, вам нужно:
1. Создать файл `.env` в корне приложения.
   Все необходимые для работы приложения переменные окружения указаны в `env.example`.
   При необходимости, вы можете создать свои переменные окружения.

3. В папке `tgi` приведён пример запуска LLM на базе Text Generation Inference (TGI) с использованием GPU. Вы можете запустить LLM отдельным контейнером, используя инструкцию в папке `tgi` либо добавить запуск LLM-модели в `docker-compose.yaml` основного приложения: пример конфигурации можно посмотреть в файле `docker-compose_with_llm.yaml`
  
4. Запустите приложение из корня проекта:
    ```bash
   docker compose up --build
    ```
5. Для корректной остановки приложения выполните:
   ```bash
   docker compose down
   ```
