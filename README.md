# Employee Department Tree

Решение тестового задания: [Система управления сотрудниками с древовидной структурой отделов](https://docs.google.com/document/d/1mbZvp7GbTknanOjKF9IrPB7Zu4-tBnOHf09__HBLkqs/edit)

## Описание

Django веб-приложение для управления сотрудниками и отделами с иерархической структурой до 5 уровней вложенности. Система предоставляет административный интерфейс для управления данными и веб-интерфейс для просмотра древовидной структуры организации.

## Основные возможности

- **Административная панель Django** для CRUD операций с сотрудниками и отделами
- **Древовидный интерфейс** с возможностью сворачивания/разворачивания узлов
- **Иерархическая структура отделов** до 5 уровней вложенности
- **Ленивая загрузка данных** для оптимизации производительности
- **Пагинация** для работы с большими объемами данных
- **Кэширование** для улучшения производительности
- **Поиск сотрудников** по имени и должности
- **Генерация тестовых данных** через Django management команду
- **Адаптивный дизайн** с использованием Bootstrap

## Технические требования

- Python 3.14+
- Django 6.0+
- PostgreSQL (основная БД) / SQLite (для разработки)
- Bootstrap 5 (для UI)

## Установка и настройка

### 1. Клонирование репозитория

```bash
git clone <repository-url>
cd employee_department_tree
```

### 2. Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate     # Windows
```

### 3. Установка зависимостей

```bash
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

Скопируйте файл `.env.example` в `.env` и настройте переменные:

```bash
cp employee_department_tree/.env.example employee_department_tree/.env
```

Основные переменные в `.env`:

```env
SECRET_KEY=your-secret-key-here
MODE=DEV  # DEV для разработки, PROD для продакшена
DEBUG=True

# PostgreSQL (опционально, по умолчанию используется SQLite)
DB_NAME=employee_db
DB_USER=postgres
DB_PASSWORD=password
DB_HOST=localhost
DB_PORT=5432

ALLOWED_HOSTS=localhost,127.0.0.1
```

### 5. Применение миграций

```bash
python manage.py migrate
```

### 6. Создание суперпользователя

```bash
python manage.py createsuperuser
```

### 7. Генерация тестовых данных (опционально)

```bash
# Генерация данных по умолчанию (50,000 сотрудников, 25 отделов)
python manage.py generate_test_data

# Кастомная генерация
python manage.py generate_test_data --employees 10000 --departments 15 --max-depth 4

# Очистка существующих данных и генерация новых
python manage.py generate_test_data --clear --employees 5000 --departments 10
```

### 8. Запуск сервера разработки

```bash
python manage.py runserver
```

Приложение будет доступно по адресу: http://127.0.0.1:8000/

## Структура проекта

```
employee_department_tree/
├── employee_department_tree/    # Основные настройки Django
│   ├── settings.py             # Конфигурация проекта
│   ├── urls.py                 # Основные URL маршруты
│   └── .env                    # Переменные окружения
├── employees/                   # Основное приложение
│   ├── models.py               # Модели Department и Employee
│   ├── views.py                # Представления и API endpoints
│   ├── admin.py                # Настройки админ-панели
│   ├── urls.py                 # URL маршруты приложения
│   └── management/commands/    # Django команды
│       └── generate_test_data.py
├── templates/                   # HTML шаблоны
│   ├── base.html               # Базовый шаблон
│   └── employees/
│       └── tree_view.html      # Главная страница с деревом
├── static/                     # Статические файлы (CSS, JS)
├── .kiro/specs/                # Спецификации проекта
├── requirements.txt            # Python зависимости
└── manage.py                   # Django утилита управления
```

## Использование

### Административная панель

1. Перейдите на http://127.0.0.1:8000/admin/
2. Войдите под учетной записью суперпользователя
3. Управляйте отделами и сотрудниками через интерфейс Django Admin

### Веб-интерфейс

1. Откройте главную страницу: http://127.0.0.1:8000/
2. Просматривайте древовидную структуру отделов
3. Кликайте на отделы для разворачивания/сворачивания
4. Используйте поиск для нахождения сотрудников

### API Endpoints

- `GET /` - Главная страница с деревом отделов
- `GET /load-children/<department_id>/` - Загрузка дочерних элементов отдела
- `GET /department-stats/<department_id>/` - Статистика по отделу
- `GET /search-employees/` - Поиск сотрудников

## Модели данных

### Department (Отдел)
- `name` - Название отдела
- `parent` - Родительский отдел (TreeForeignKey)
- `created_at` - Дата создания

### Employee (Сотрудник)
- `full_name` - ФИО сотрудника
- `position` - Должность
- `hire_date` - Дата приема на работу
- `salary` - Заработная плата
- `department` - Отдел (ForeignKey)
- `created_at` - Дата создания записи

## Оптимизация производительности

- **MPTT (Modified Preorder Tree Traversal)** для эффективной работы с иерархией
- **Кэширование** запросов с использованием Django Cache Framework
- **Ленивая загрузка** дочерних элементов через AJAX
- **Пагинация** для больших списков сотрудников
- **Оптимизированные запросы** с использованием select_related и prefetch_related
- **Индексы базы данных** для улучшения производительности поиска

## Тестирование

Проект включает тесты с использованием pytest и property-based testing:

```bash
# Запуск всех тестов
pytest

# Запуск с покрытием кода
pytest --cov=employees

# Запуск конкретного теста
pytest employees/tests.py::TestDepartmentModel
```

## Развертывание

### Для продакшена:

1. Установите переменную `MODE=PROD` в `.env`
2. Настройте PostgreSQL базу данных
3. Настройте веб-сервер (nginx + gunicorn)
4. Соберите статические файлы: `python manage.py collectstatic`
5. Примените миграции: `python manage.py migrate`

## Зависимости

Основные библиотеки:

- **Django 6.0+** - Веб-фреймворк
- **django-mptt** - Для работы с древовидными структурами
- **psycopg2-binary** - PostgreSQL адаптер
- **Faker** - Генерация тестовых данных
- **pytest** - Тестирование
- **hypothesis** - Property-based тестирование

## Лицензия

Этот проект создан как решение тестового задания.

## Автор

Тимофеев Евгений

[pythonista@timofeeves.ru](pythonista@timofeeves.ru)
