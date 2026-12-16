-- Book Club: база данных книжного клуба.
-- Учебный проект по дисциплине «Базы данных».
-- Скрипт создаёт структуру базы и загружает примеры данных.

DROP TABLE IF EXISTS refreshments, attendance, reviews, meetings,
                    venues, books, genres, authors, members CASCADE;

CREATE TABLE authors (
    id         SERIAL PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    country    VARCHAR(60),
    birth_year INT
);

CREATE TABLE genres (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(60) NOT NULL,
    description TEXT
);

CREATE TABLE books (
    id        SERIAL PRIMARY KEY,
    title     VARCHAR(200) NOT NULL,
    author_id INT NOT NULL REFERENCES authors(id) ON DELETE CASCADE,
    genre_id  INT REFERENCES genres(id) ON DELETE SET NULL,
    year      INT CHECK (year BETWEEN 0 AND 2100),
    pages     INT CHECK (pages > 0),
    UNIQUE (title, author_id)
);

CREATE TABLE members (
    id        SERIAL PRIMARY KEY,
    name      VARCHAR(120) NOT NULL,
    email     VARCHAR(120) NOT NULL UNIQUE,
    joined_on DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE venues (
    id      SERIAL PRIMARY KEY,
    title   VARCHAR(120) NOT NULL,
    address VARCHAR(200)
);

CREATE TABLE meetings (
    id       SERIAL PRIMARY KEY,
    book_id  INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    venue_id INT REFERENCES venues(id) ON DELETE SET NULL,
    held_on  DATE NOT NULL,
    notes    TEXT
);

CREATE TABLE attendance (
    id         SERIAL PRIMARY KEY,
    meeting_id INT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    member_id  INT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    UNIQUE (meeting_id, member_id)
);

CREATE TABLE reviews (
    id         SERIAL PRIMARY KEY,
    book_id    INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    member_id  INT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    rating     INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    body       TEXT,
    created_on DATE NOT NULL DEFAULT CURRENT_DATE,
    UNIQUE (book_id, member_id)
);

CREATE TABLE refreshments (
    id         SERIAL PRIMARY KEY,
    meeting_id INT NOT NULL REFERENCES meetings(id) ON DELETE CASCADE,
    member_id  INT NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    dish       VARCHAR(120) NOT NULL
);

/* ---------- Примеры данных ---------- */

INSERT INTO authors (name, country, birth_year) VALUES
    ('Михаил Булгаков', 'Россия', 1891),
    ('Фрэнк Герберт',   'США',    1920),
    ('Стивен Кинг',     'США',    1947),
    ('Филип Дик',       'США',    1928),
    ('Харпер Ли',       'США',    1926);

INSERT INTO genres (title, description) VALUES
    ('Классика',    'Признанные произведения мировой литературы'),
    ('Фантастика',  'Миры будущего и альтернативные реальности'),
    ('Хоррор',      'Страшные истории о сверхъестественном');

INSERT INTO books (title, author_id, genre_id, year, pages) VALUES
    ('Мастер и Маргарита', 1, 1, 1967,  480),
    ('Дюна',               2, 2, 1965,  604),
    ('Оно',                3, 3, 1986, 1136),
    ('Убик',               4, 2, 1969,  224),
    ('Убить пересмешника', 5, 1, 1960,  336);

INSERT INTO members (name, email, joined_on) VALUES
    ('Ольга Смирнова',    'olga@example.com',    '2025-09-10'),
    ('Павел Иванов',      'pavel@example.com',   '2025-09-10'),
    ('Мария Куликова',    'maria@example.com',   '2025-10-02'),
    ('Дмитрий Ершов',     'dmitry@example.com',  '2025-10-02'),
    ('Александр Петров',  'alexander@example.com', '2025-11-18');

INSERT INTO venues (title, address) VALUES
    ('Кафе «Синяя птица»',   'ул. Республики, 15'),
    ('Центральная библиотека', 'пр. Победы, 4'),
    ('Квартира Ольги',       'ул. Ленина, 21, кв. 12');

INSERT INTO meetings (book_id, venue_id, held_on, notes) VALUES
    (1, 1, '2026-10-10', 'Обсудили финал романа и образ Воланда'),
    (2, 2, '2026-11-14', 'Говорили о мире Дюны и политике Плеяд'),
    (5, 3, '2026-12-12', 'Итоги года, выбрали книгу на январь');

INSERT INTO attendance (meeting_id, member_id) VALUES
    (1, 1), (1, 2), (1, 3),
    (2, 1), (2, 2), (2, 4), (2, 5),
    (3, 1), (3, 3), (3, 5);

INSERT INTO reviews (book_id, member_id, rating, body, created_on) VALUES
    (1, 1, 5, 'Финал держит в напряжении до последней страницы.', '2026-10-11'),
    (1, 2, 4, 'Многослойный роман, местами тяжеловат.',          '2026-10-11'),
    (2, 4, 5, 'Лучшая научно-фантастическая эпопея.',            '2026-11-15'),
    (5, 1, 5, 'Аттикус Финч — образец честности.',               '2026-12-13');

INSERT INTO refreshments (meeting_id, member_id, dish) VALUES
    (1, 1, 'Шарлотка с яблоками'),
    (1, 3, 'Домашнее печенье'),
    (2, 2, 'Чизкейк'),
    (2, 5, 'Фруктовая тарелка'),
    (3, 3, 'Медовик');
