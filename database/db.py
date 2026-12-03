import aiosqlite
from contextlib import asynccontextmanager
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DB_NAME = BASE_DIR / "artmarket.db"

@asynccontextmanager
async def get_db():

    async with aiosqlite.connect(DB_NAME) as db:

        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("PRAGMA busy_timeout = 5000")

        yield db


async def init_db():
    async with get_db() as db:
        await db.execute("PRAGMA journal_mode = WAL")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS portfolio (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                file_id TEXT NOT NULL,
                description TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES artists(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS artists (
                user_id INTEGER PRIMARY KEY,
                nickname TEXT NOT NULL,
                style TEXT NOT NULL,
                description TEXT NOT NULL,
                price INTEGER NOT NULL,
                deadline TEXT NOT NULL,
                available INTEGER DEFAULT 1,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                user_id INTEGER NOT NULL,
                artist_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (user_id, artist_id),

                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (artist_id) REFERENCES artists(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                description TEXT NOT NULL,
                style TEXT NOT NULL,
                budget INTEGER NOT NULL,
                deadline TEXT NOT NULL,
                reference_id TEXT,
                status TEXT DEFAULT 'open',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                artist_id INTEGER NOT NULL,
                price INTEGER NOT NULL,
                deadline TEXT NOT NULL,
                message TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (order_id, artist_id),

                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (artist_id) REFERENCES artists(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL UNIQUE,
                customer_id INTEGER NOT NULL,
                artist_id INTEGER NOT NULL,
                rating INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
                comment TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (customer_id) REFERENCES users(id),
                FOREIGN KEY (artist_id) REFERENCES artists(user_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS likes (
                user_id INTEGER NOT NULL,
                artwork_id INTEGER NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                PRIMARY KEY (user_id, artwork_id),

                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (artwork_id) REFERENCES portfolio(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS banned_users (
                user_id INTEGER PRIMARY KEY,
                reason TEXT NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                reporter_id INTEGER NOT NULL,
                target_type TEXT NOT NULL,
                target_id INTEGER NOT NULL,
                reason TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                UNIQUE (reporter_id, target_type, target_id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS user_agreements (
                user_id INTEGER PRIMARY KEY,
                version INTEGER NOT NULL,
                accepted_at DATETIME DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS cancellation_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                requester_id INTEGER NOT NULL,
                reason TEXT NOT NULL,

                status TEXT NOT NULL DEFAULT 'pending',

                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                resolved_at DATETIME,
                reminder_sent INTEGER DEFAULT 0,

                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (requester_id) REFERENCES users(id)
            )
        """)

        async with db.execute(
            "PRAGMA table_info(cancellation_requests)"
        ) as cursor:

            columns = await cursor.fetchall()

        column_names = [
            column[1] for column in columns
        ]

        if "reminder_at" not in column_names:

            await db.execute("""
                ALTER TABLE cancellation_requests
                ADD COLUMN reminder_at DATETIME
            """)

        await db.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS
                unique_pending_cancellation
            ON cancellation_requests(order_id)
            WHERE status = 'pending'
        """)

        async with db.execute(
            "PRAGMA table_info(orders)"
        ) as cursor:

            columns = await cursor.fetchall()

        column_names = [
            column[1] for column in columns
        ]

        if "ever_submitted" not in column_names:

            await db.execute("""
                ALTER TABLE orders
                ADD COLUMN ever_submitted
                INTEGER NOT NULL DEFAULT 0
            """)

            await db.execute("""
                UPDATE orders
                SET ever_submitted = 1
                WHERE status IN (
                    'in_progress',
                    'submitted',
                    'completed'
                )
            """)

        # Индексы портфолио
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_portfolio_user
            ON portfolio(user_id, id DESC)
        """)

        # Индексы каталога художников
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_artists_available
            ON artists(available, created_at DESC, user_id DESC)
        """)

        # Индексы избранного
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_favorites_user_date
            ON favorites(user_id, created_at DESC)
        """)

        # Индексы заказов
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_status
            ON orders(status, id DESC)
        """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_user
            ON orders(user_id, id DESC)
        """)

        # Индексы откликов
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_applications_artist
            ON applications(artist_id, id DESC)
        """)

        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_applications_order
            ON applications(order_id, status)
        """)

        # Индексы отзывов
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_reviews_artist
            ON reviews(artist_id, id DESC)
        """)

        # Индексы лайков
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_likes_artwork
            ON likes(artwork_id)
        """)

        # Индексы жалоб
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_reports_status
            ON reports(status, id DESC)
        """)

        # Индексы запросов отмены
        await db.execute("""
            CREATE INDEX IF NOT EXISTS idx_cancellation_pending_time
            ON cancellation_requests(created_at)
            WHERE status = 'pending'
        """)

        async with db.execute(
            "PRAGMA table_info(artists)"
        ) as cursor:

            columns = await cursor.fetchall()

        if "is_deleted" not in [
            column[1] for column in columns
        ]:

            await db.execute("""
                ALTER TABLE artists
                ADD COLUMN is_deleted
                INTEGER NOT NULL DEFAULT 0
            """)
        async with db.execute(
            "PRAGMA table_info(orders)"
        ) as cursor:

            columns = await cursor.fetchall()

        if "hidden_by_owner" not in [
            column[1] for column in columns
        ]:

            await db.execute("""
                ALTER TABLE orders

                ADD COLUMN hidden_by_owner
                INTEGER NOT NULL DEFAULT 0
            """)

        await db.execute("""
            CREATE TABLE IF NOT EXISTS admin_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                admin_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                target_id INTEGER NOT NULL,
                details TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        await db.commit()


async def add_user(user_id, username, full_name):
    async with get_db() as db:

        await db.execute("""
            INSERT INTO users (id, username, full_name)
            VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                username = excluded.username,
                full_name = excluded.full_name
        """, (user_id, username, full_name))

        await db.commit()


async def add_artist(user_id, nickname, style,
                     description, price, deadline):

    async with get_db() as db:

        await db.execute("""
            INSERT INTO artists (
                user_id, nickname, style,
                description, price, deadline
            )
            VALUES (?, ?, ?, ?, ?, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                nickname = excluded.nickname,
                style = excluded.style,
                description = excluded.description,
                price = excluded.price,
                deadline = excluded.deadline,

                available = CASE
                    WHEN artists.is_deleted = 1 THEN 1
                    ELSE artists.available
                END,

                is_deleted = 0

        """, (user_id, nickname, style,
              description, price, deadline))

        await db.commit()


async def get_artist(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM artists

            WHERE user_id = ?
            AND is_deleted = 0

        """, (user_id,)) as cursor:

            return await cursor.fetchone()

async def add_artwork(user_id, file_id, description):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT INTO portfolio (user_id, file_id, description)
            SELECT ?, ?, ?
            WHERE EXISTS (
                SELECT 1 FROM artists
                WHERE user_id = ?
                AND is_deleted = 0
            )
            AND (
                SELECT COUNT(*) FROM portfolio
                WHERE user_id = ?
            ) < 10
        """, (user_id, file_id, description, user_id, user_id))

        await db.commit()

        return cursor.rowcount == 1


async def get_portfolio(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM portfolio
            WHERE user_id = ?
            ORDER BY id DESC
        """, (user_id,)) as cursor:

            return await cursor.fetchall()


async def delete_artwork(artwork_id, user_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT id FROM portfolio
            WHERE id = ? AND user_id = ?
        """, (artwork_id, user_id)) as cursor:

            artwork = await cursor.fetchone()

        if not artwork:
            await db.rollback()
            return False

        await db.execute("""
            DELETE FROM likes
            WHERE artwork_id = ?
        """, (artwork_id,))

        await db.execute("""
            DELETE FROM portfolio
            WHERE id = ? AND user_id = ?
        """, (artwork_id, user_id))

        await db.commit()

        return True
    
async def get_artists():

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT artists.*, users.username
            FROM artists
            JOIN users ON artists.user_id = users.id
            WHERE artists.available = 1
            AND artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )
            ORDER BY artists.created_at DESC, artists.user_id DESC
        """) as cursor:

            return await cursor.fetchall()


async def count_artists():

    async with get_db() as db:

        async with db.execute("""
            SELECT COUNT(*) FROM artists
        """) as cursor:

            result = await cursor.fetchone()

            return result[0]

async def add_favorite(user_id, artist_id):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT OR IGNORE INTO favorites (
                user_id, artist_id
            )

            SELECT ?, ?

            WHERE EXISTS (
                SELECT 1 FROM users
                WHERE id = ?
            )

            AND EXISTS (
                SELECT 1 FROM artists
                WHERE user_id = ?
                AND is_deleted = 0

                AND user_id NOT IN (
                    SELECT user_id FROM banned_users
                )
            )

            AND ? NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (
            user_id,
            artist_id,
            user_id,
            artist_id,
            user_id
        ))

        await db.commit()

        return cursor.rowcount == 1

async def remove_favorite(user_id, artist_id):

    async with get_db() as db:

        await db.execute("""
            DELETE FROM favorites
            WHERE user_id = ? AND artist_id = ?
        """, (user_id, artist_id))

        await db.commit()


async def get_favorites(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT artists.*, users.username
            FROM favorites
            JOIN artists
                ON favorites.artist_id = artists.user_id
            JOIN users
                ON artists.user_id = users.id
            WHERE favorites.user_id = ?
            AND artists.is_deleted = 0
            AND artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )
            ORDER BY favorites.created_at DESC
        """, (user_id,)) as cursor:

            return await cursor.fetchall()

async def search_artists(
    nickname=None,
    style=None,
    max_price=None
):

    artists = await get_artists()

    results = []

    for artist in artists:

        if nickname:
            if nickname.casefold() not in artist["nickname"].casefold():
                continue

        if style:

            artist_styles = [
                item.strip().casefold()
                for item in artist["style"].split(",")
            ]

            if style.casefold() not in artist_styles:
                continue

        if max_price is not None:
            if artist["price"] > max_price:
                continue

        results.append(artist)

    return results

async def add_order(
    user_id, title, description,
    style, budget, deadline, reference_id
):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT COUNT(*) FROM orders
            WHERE user_id = ?
            AND status = 'open'
        """, (user_id,)) as cursor:

            count = (await cursor.fetchone())[0]

        if count >= 5:

            await db.rollback()
            return None

        cursor = await db.execute("""
            INSERT INTO orders (
                user_id, title, description,
                style, budget, deadline, reference_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id, title, description,
            style, budget, deadline, reference_id
        ))

        await db.commit()

        return cursor.lastrowid

async def get_orders():

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT orders.*, users.username
            FROM orders
            JOIN users ON orders.user_id = users.id
            WHERE orders.status = 'open'
            AND orders.user_id NOT IN (
                SELECT user_id FROM banned_users
            )
            ORDER BY orders.id DESC
        """) as cursor:

            return await cursor.fetchall()


async def get_order(order_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT orders.*, users.username
            FROM orders
            JOIN users ON orders.user_id = users.id
            WHERE orders.id = ?
        """, (order_id,)) as cursor:

            return await cursor.fetchone()


async def get_my_orders(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM orders

            WHERE user_id = ?
            AND hidden_by_owner = 0

            ORDER BY id DESC

        """, (user_id,)) as cursor:

            return await cursor.fetchall()
        
async def close_order(order_id, user_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE orders
            SET status = 'closed'
            WHERE id = ?
            AND user_id = ?
            AND status = 'open'
        """, (order_id, user_id))

        closed = cursor.rowcount == 1

        if closed:

            await db.execute("""
                UPDATE applications
                SET status = 'rejected'
                WHERE order_id = ?
                AND status = 'pending'
            """, (order_id,))

        await db.commit()

        return closed

async def add_application(
    order_id, artist_id, price,
    deadline, message
):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT OR IGNORE INTO applications (
                order_id, artist_id, price,
                deadline, message
            )

            SELECT ?, ?, ?, ?, ?

            WHERE EXISTS (
                SELECT 1 FROM orders
                WHERE id = ?
                AND status = 'open'
                AND user_id != ?
                AND user_id NOT IN (
                    SELECT user_id FROM banned_users
                )
            )

            AND EXISTS (
                SELECT 1 FROM artists
                WHERE user_id = ?
                AND is_deleted = 0
                AND user_id NOT IN (
                    SELECT user_id FROM banned_users
                )
            )

        """, (
            order_id, artist_id, price,
            deadline, message,
            order_id, artist_id, artist_id
        ))

        await db.commit()

        if cursor.rowcount == 1:
            return cursor.lastrowid

        return None
    
async def get_application(application_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT applications.*,
                   artists.nickname,
                   artists.style,
                   orders.user_id AS customer_id,
                   orders.title AS order_title
            FROM applications
            JOIN artists
                ON applications.artist_id = artists.user_id
            JOIN orders
                ON applications.order_id = orders.id
            WHERE applications.id = ?
        """, (application_id,)) as cursor:

            return await cursor.fetchone()


async def get_order_applications(order_id, customer_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT applications.*,
                   artists.nickname,
                   artists.style,
                   orders.user_id AS customer_id,
                   orders.title AS order_title
            FROM applications
            JOIN artists
                ON applications.artist_id = artists.user_id
            JOIN orders
                ON applications.order_id = orders.id
            WHERE applications.order_id = ?
            AND orders.user_id = ?
            ORDER BY applications.id DESC
        """, (order_id, customer_id)) as cursor:

            return await cursor.fetchall()


async def get_my_applications(artist_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT applications.*, orders.title
            FROM applications
            JOIN orders
                ON applications.order_id = orders.id
            WHERE artist_id = ?
            ORDER BY applications.id DESC
        """, (artist_id,)) as cursor:

            return await cursor.fetchall()

async def accept_application(application_id, customer_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT applications.order_id

            FROM applications

            JOIN orders
                ON applications.order_id = orders.id

            WHERE applications.id = ?
            AND applications.status = 'pending'
            AND orders.user_id = ?
            AND orders.status = 'open'

            AND applications.artist_id NOT IN (
                SELECT user_id FROM banned_users
            )

            AND orders.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (application_id, customer_id)) as cursor:

            application = await cursor.fetchone()

        if not application:

            await db.rollback()
            return False

        order_id = application[0]

        await db.execute("""
            UPDATE applications
            SET status = 'accepted'
            WHERE id = ?
        """, (application_id,))

        await db.execute("""
            UPDATE applications
            SET status = 'rejected'
            WHERE order_id = ?
            AND id != ?
            AND status = 'pending'
        """, (order_id, application_id))

        await db.execute("""
            UPDATE orders
            SET status = 'assigned'
            WHERE id = ?
        """, (order_id,))
        await db.commit()

        return True


async def reject_application(application_id, customer_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE applications
            SET status = 'rejected'
            WHERE id = ?
            AND status = 'pending'
            AND order_id IN (
                SELECT id FROM orders
                WHERE user_id = ?
                AND status = 'open'
            )
        """, (application_id, customer_id))

        await db.commit()

        return cursor.rowcount == 1


async def get_deals(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT orders.*,
                   applications.artist_id,
                   applications.price AS agreed_price,
                   applications.deadline AS agreed_deadline,
                   artists.nickname,
                   customer.username AS customer_username,
                   artist.username AS artist_username

            FROM orders

            JOIN applications
                ON orders.id = applications.order_id

            JOIN artists
                ON applications.artist_id = artists.user_id

            JOIN users AS customer
                ON orders.user_id = customer.id

            JOIN users AS artist
                ON applications.artist_id = artist.id

            WHERE applications.status = 'accepted'

            AND (
                orders.user_id = ?
                OR applications.artist_id = ?
            )

            ORDER BY orders.id DESC

        """, (user_id, user_id)) as cursor:

            return await cursor.fetchall()


async def get_deal(order_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT orders.*,
                   applications.artist_id,
                   applications.price AS agreed_price,
                   applications.deadline AS agreed_deadline,
                   artists.nickname

            FROM orders

            JOIN applications
                ON orders.id = applications.order_id

            JOIN artists
                ON applications.artist_id = artists.user_id

            WHERE orders.id = ?
            AND applications.status = 'accepted'

        """, (order_id,)) as cursor:

            return await cursor.fetchone()


async def submit_deal(order_id, artist_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE orders

            SET status = 'submitted',
                ever_submitted = 1

            WHERE id = ?
            AND status = 'in_progress'

            AND EXISTS (
                SELECT 1 FROM applications
                WHERE order_id = orders.id
                AND artist_id = ?
                AND status = 'accepted'
            )

        """, (order_id, artist_id))

        await db.commit()

        return cursor.rowcount == 1
    
async def complete_deal(order_id, customer_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        cursor = await db.execute("""
            UPDATE orders
            SET status = 'completed'

            WHERE id = ?
            AND user_id = ?
            AND status = 'submitted'

        """, (order_id, customer_id))

        if cursor.rowcount != 1:

            await db.rollback()
            return False

        await db.execute("""
            UPDATE cancellation_requests
            SET status = 'superseded',
                resolved_at = CURRENT_TIMESTAMP

            WHERE order_id = ?
            AND status = 'pending'

        """, (order_id,))

        await db.commit()

        return True


async def return_deal(order_id, customer_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE orders
            SET status = 'in_progress'

            WHERE id = ?
            AND user_id = ?
            AND status = 'submitted'

        """, (order_id, customer_id))

        await db.commit()

        return cursor.rowcount == 1

async def add_review(
    order_id, customer_id, rating, comment
):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT OR IGNORE INTO reviews (
                order_id,
                customer_id,
                artist_id,
                rating,
                comment
            )

            SELECT orders.id,
                   orders.user_id,
                   applications.artist_id,
                   ?,
                   ?

            FROM orders

            JOIN applications
                ON orders.id = applications.order_id

            WHERE orders.id = ?
            AND orders.user_id = ?
            AND orders.status = 'completed'
            AND applications.status = 'accepted'

        """, (
            rating, comment,
            order_id, customer_id
        ))

        await db.commit()

        return cursor.rowcount == 1


async def get_review(order_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM reviews
            WHERE order_id = ?
        """, (order_id,)) as cursor:

            return await cursor.fetchone()


async def get_artist_reviews(artist_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT reviews.*, orders.title

            FROM reviews

            JOIN orders
                ON reviews.order_id = orders.id

            WHERE reviews.artist_id = ?

            AND reviews.artist_id NOT IN (
                SELECT user_id FROM banned_users
            )
            ORDER BY reviews.id DESC
            LIMIT 10

        """, (artist_id,)) as cursor:

            return await cursor.fetchall()


async def get_artist_stats(artist_id):

    async with get_db() as db:

        async with db.execute("""
            SELECT AVG(rating), COUNT(*)
            FROM reviews
            WHERE artist_id = ?
        """, (artist_id,)) as cursor:

            rating, reviews_count = await cursor.fetchone()

        async with db.execute("""
            SELECT COUNT(*)

            FROM orders

            JOIN applications
                ON orders.id = applications.order_id

            WHERE applications.artist_id = ?
            AND applications.status = 'accepted'
            AND orders.status = 'completed'

        """, (artist_id,)) as cursor:

            completed = (await cursor.fetchone())[0]

        return {
            "rating": round(rating, 1) if rating is not None else None,
            "reviews_count": reviews_count,
            "completed": completed
        }

async def get_gallery(sort="new", style=None):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT portfolio.*,
                   artists.nickname,
                   artists.style,
                   COUNT(likes.user_id) AS likes_count

            FROM portfolio

            JOIN artists
                ON portfolio.user_id = artists.user_id

            LEFT JOIN likes
                ON portfolio.id = likes.artwork_id
            WHERE portfolio.user_id NOT IN (
                SELECT user_id FROM banned_users
            )
                            
            GROUP BY portfolio.id

            ORDER BY portfolio.id DESC

        """) as cursor:

            works = list(await cursor.fetchall())

    if style:

        works = [
            work for work in works
            if style.casefold() in [
                item.strip().casefold()
                for item in work["style"].split(",")
            ]
        ]

    if sort == "popular":

        works.sort(
            key=lambda work: (
                work["likes_count"],
                work["id"]
            ),
            reverse=True
        )

    return works


async def has_like(user_id, artwork_id):

    async with get_db() as db:

        async with db.execute("""
            SELECT 1 FROM likes
            WHERE user_id = ?
            AND artwork_id = ?
        """, (user_id, artwork_id)) as cursor:

            return await cursor.fetchone() is not None


async def toggle_like(user_id, artwork_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT user_id FROM portfolio

            WHERE id = ?

            AND user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (artwork_id,)) as cursor:

            artwork = await cursor.fetchone()

        if artwork is None:
            await db.rollback()
            return None

        if artwork[0] == user_id:
            await db.rollback()
            return None

        cursor = await db.execute("""
            DELETE FROM likes
            WHERE user_id = ?
            AND artwork_id = ?
        """, (user_id, artwork_id))

        if cursor.rowcount == 1:

            liked = False

        else:

            await db.execute("""
                INSERT INTO likes (user_id, artwork_id)
                VALUES (?, ?)
            """, (user_id, artwork_id))

            liked = True

        await db.commit()

        return liked


async def ban_user(user_id, reason):

    async with get_db() as db:

        await db.execute("""
            INSERT INTO banned_users (user_id, reason)
            VALUES (?, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                reason = excluded.reason

        """, (user_id, reason))

        await db.commit()


async def unban_user(user_id):

    async with get_db() as db:

        cursor = await db.execute("""
            DELETE FROM banned_users
            WHERE user_id = ?
        """, (user_id,))

        await db.commit()

        return cursor.rowcount == 1


async def get_ban(user_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM banned_users
            WHERE user_id = ?
        """, (user_id,)) as cursor:

            return await cursor.fetchone()


async def user_exists(user_id):

    async with get_db() as db:

        async with db.execute("""
            SELECT 1 FROM users
            WHERE id = ?
        """, (user_id,)) as cursor:

            return await cursor.fetchone() is not None

async def add_report(
    reporter_id, target_type, target_id, reason
):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT OR IGNORE INTO reports (
                reporter_id,
                target_type,
                target_id,
                reason
            )
            VALUES (?, ?, ?, ?)
        """, (
            reporter_id,
            target_type,
            target_id,
            reason
        ))

        await db.commit()

        if cursor.rowcount == 1:
            return cursor.lastrowid

        return None


async def get_reports():

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM reports
            WHERE status = 'pending'
            ORDER BY id DESC
            LIMIT 20
        """) as cursor:

            return await cursor.fetchall()


async def get_report(report_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT * FROM reports
            WHERE id = ?
        """, (report_id,)) as cursor:

            return await cursor.fetchone()


async def resolve_report(report_id, status):

    if status not in ("resolved", "rejected"):
        return False

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE reports
            SET status = ?
            WHERE id = ?
            AND status = 'pending'
        """, (status, report_id))

        await db.commit()

        return cursor.rowcount == 1

async def get_target_owner(target_type, target_id):

    queries = {
        "artist": """
            SELECT user_id FROM artists
            WHERE user_id = ?
        """,

        "artwork": """
            SELECT user_id FROM portfolio
            WHERE id = ?
        """,

        "order": """
            SELECT user_id FROM orders
            WHERE id = ?
        """
    }

    query = queries.get(target_type)

    if query is None:
        return None

    async with get_db() as db:

        async with db.execute(
            query, (target_id,)
        ) as cursor:

            result = await cursor.fetchone()

            return result[0] if result else None

async def get_platform_stats():

    queries = {
        "users": "SELECT COUNT(*) FROM users",

        "artists": """
            SELECT COUNT(*) FROM artists
            WHERE is_deleted = 0
        """,

        "artworks": """
            SELECT COUNT(*) FROM portfolio
        """,

        "orders": """
            SELECT COUNT(*) FROM orders
            WHERE status != 'deleted'
        """,

        "likes": "SELECT COUNT(*) FROM likes",

        "banned": "SELECT COUNT(*) FROM banned_users",

        "completed": """
            SELECT COUNT(*) FROM orders
            WHERE status = 'completed'
        """,

        "reports": """
            SELECT COUNT(*) FROM reports
            WHERE status = 'pending'
        """
    }

    stats = {}

    async with get_db() as db:

        for key, query in queries.items():

            async with db.execute(query) as cursor:

                result = await cursor.fetchone()

                stats[key] = result[0]

    return stats

async def toggle_availability(user_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE artists
            SET available = 1 - available
            WHERE user_id = ?
            AND is_deleted = 0
        """, (user_id,))

        if cursor.rowcount != 1:

            await db.rollback()
            return None

        async with db.execute("""
            SELECT available FROM artists
            WHERE user_id = ?
        """, (user_id,)) as cursor:

            result = await cursor.fetchone()

        await db.commit()

        return bool(result[0])

async def accept_rules(user_id, version):

    async with get_db() as db:

        await db.execute("""
            INSERT INTO user_agreements (
                user_id, version
            )
            VALUES (?, ?)

            ON CONFLICT(user_id) DO UPDATE SET
                version = excluded.version,
                accepted_at = CURRENT_TIMESTAMP

        """, (user_id, version))

        await db.commit()


async def has_accepted_rules(user_id, version):

    async with get_db() as db:

        async with db.execute("""
            SELECT 1 FROM user_agreements
            WHERE user_id = ?
            AND version = ?
        """, (user_id, version)) as cursor:

            return await cursor.fetchone() is not None

async def start_deal(order_id, artist_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE orders
            SET status = 'in_progress'

            WHERE id = ?
            AND status = 'assigned'

            AND EXISTS (
                SELECT 1 FROM applications
                WHERE order_id = orders.id
                AND artist_id = ?
                AND status = 'accepted'
                AND artist_id NOT IN (
                    SELECT user_id FROM banned_users
                )
            )

            AND user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (order_id, artist_id))

        await db.commit()

        return cursor.rowcount == 1


async def cancel_unstarted_deal(order_id, user_id):

    async with get_db() as db:

        cursor = await db.execute("""
            UPDATE orders
            SET status = 'cancelled'

            WHERE id = ?
            AND status = 'assigned'

            AND EXISTS (
                SELECT 1 FROM applications
                WHERE order_id = orders.id
                AND status = 'accepted'

                AND (
                    orders.user_id = ?
                    OR artist_id = ?
                )
            )

        """, (order_id, user_id, user_id))

        await db.commit()

        return cursor.rowcount == 1

async def get_cancellation(order_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT *
            FROM cancellation_requests
            WHERE order_id = ?
            AND status = 'pending'
        """, (order_id,)) as cursor:

            return await cursor.fetchone()

async def request_cancellation(order_id, user_id, reason):

    async with get_db() as db:

        cursor = await db.execute("""
            INSERT OR IGNORE INTO cancellation_requests (
                order_id,
                requester_id,
                reason
            )

            SELECT orders.id, ?, ?

            FROM orders

            JOIN applications
                ON applications.order_id = orders.id

            WHERE orders.id = ?
            AND orders.status IN ('in_progress', 'submitted')
            AND applications.status = 'accepted'

            AND (
                orders.user_id = ?
                OR applications.artist_id = ?
            )

            AND ? NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (
            user_id,
            reason,
            order_id,
            user_id,
            user_id,
            user_id
        ))

        await db.commit()

        if cursor.rowcount == 1:
            return cursor.lastrowid

        return None

async def resolve_cancellation(request_id, user_id, action):

    if action not in ("accepted", "rejected", "withdrawn"):
        return None

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT cancellation_requests.*,
                   orders.user_id AS customer_id,
                   applications.artist_id

            FROM cancellation_requests

            JOIN orders
                ON orders.id = cancellation_requests.order_id

            JOIN applications
                ON applications.order_id = orders.id

            WHERE cancellation_requests.id = ?
            AND cancellation_requests.status = 'pending'
            AND orders.status IN ('in_progress', 'submitted')
            AND applications.status = 'accepted'

            AND (
                orders.user_id = ?
                OR applications.artist_id = ?
            )

        """, (request_id, user_id, user_id)) as cursor:

            request = await cursor.fetchone()

        if not request:

            await db.rollback()
            return None

        is_requester = request["requester_id"] == user_id

        if action == "withdrawn" and not is_requester:

            await db.rollback()
            return None

        if action != "withdrawn" and is_requester:

            await db.rollback()
            return None

        await db.execute("""
            UPDATE cancellation_requests
            SET status = ?,
                resolved_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (action, request_id))

        if action == "accepted":

            await db.execute("""
                UPDATE orders
                SET status = 'cancelled'
                WHERE id = ?
            """, (request["order_id"],))

        await db.commit()

        return dict(request)

async def get_due_reminders():

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT cancellation_requests.*,
                   orders.user_id AS customer_id,
                   applications.artist_id

            FROM cancellation_requests

            JOIN orders
                ON orders.id = cancellation_requests.order_id

            JOIN applications
                ON applications.order_id = orders.id

            WHERE cancellation_requests.status = 'pending'
            AND cancellation_requests.reminder_sent = 0

            AND orders.status IN (
                'in_progress', 'submitted'
            )

            AND applications.status = 'accepted'

            AND cancellation_requests.created_at
                <= datetime('now', '-24 hours')



        """) as cursor:

            return await cursor.fetchall()

async def mark_cancellation_reminder(
    request_id, delivered
):

    async with get_db() as db:

        await db.execute("""
            UPDATE cancellation_requests

            SET reminder_sent = ?,
                reminder_at = CASE
                    WHEN ? = 1 THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END

            WHERE id = ?
            AND status = 'pending'
            AND reminder_sent = 0

        """, (
            1 if delivered else -1,
            1 if delivered else -1,
            request_id
        ))

        await db.commit()

async def process_expired_cancellations():

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT cancellation_requests.*,
                   orders.status AS order_status,
                   orders.ever_submitted,
                   orders.user_id AS customer_id,
                   applications.artist_id

            FROM cancellation_requests

            JOIN orders
                ON orders.id = cancellation_requests.order_id

            JOIN applications
                ON applications.order_id = orders.id

            WHERE cancellation_requests.status = 'pending'

            AND applications.status = 'accepted'

            AND orders.status IN (
                'in_progress', 'submitted'
            )

            AND cancellation_requests.created_at
                <= datetime('now', '-48 hours')

            AND (
                cancellation_requests.reminder_sent = -1

                OR (
                    cancellation_requests.reminder_sent = 1

                    AND cancellation_requests.reminder_at
                        <= datetime('now', '-24 hours')
                )
            )

        """) as cursor:

            requests = await cursor.fetchall()

        results = []

        for request in requests:

            cursor = await db.execute("""
                UPDATE orders

                SET status = 'cancelled'

                WHERE id = ?
                AND status = 'in_progress'
                AND ever_submitted = 0

                AND ? = 1
                AND ? IS NOT NULL

                AND user_id NOT IN (
                    SELECT user_id FROM banned_users
                )

                AND ? NOT IN (
                    SELECT user_id FROM banned_users
                )

            """, (
                request["order_id"],
                request["reminder_sent"],
                request["reminder_at"],
                request["artist_id"]
            ))

            cancelled = cursor.rowcount == 1

            await db.execute("""
                UPDATE cancellation_requests

                SET status = 'expired',
                    resolved_at = CURRENT_TIMESTAMP

                WHERE id = ?

            """, (request["id"],))

            result = dict(request)
            result["auto_cancelled"] = cancelled

            results.append(result)

        await db.commit()

        return results

async def get_orders_page(index=0):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        await db.execute("BEGIN")

        async with db.execute("""
            SELECT COUNT(*)
            FROM orders

            JOIN users ON orders.user_id = users.id

            WHERE orders.status = 'open'

            AND orders.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """) as cursor:

            total = (await cursor.fetchone())[0]

        if not 0 <= index < total:

            return None, total

        async with db.execute("""
            SELECT orders.*, users.username

            FROM orders

            JOIN users ON orders.user_id = users.id

            WHERE orders.status = 'open'

            AND orders.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

            ORDER BY orders.id DESC

            LIMIT 1 OFFSET ?

        """, (index,)) as cursor:

            order = await cursor.fetchone()

        return order, total

async def get_artists_page(index=0):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        await db.execute("BEGIN")

        async with db.execute("""
            SELECT COUNT(*)
            FROM artists

            JOIN users
                ON artists.user_id = users.id

            WHERE artists.available = 1

            AND artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """) as cursor:

            total = (await cursor.fetchone())[0]

        if not 0 <= index < total:

            return None, total

        async with db.execute("""
            SELECT artists.*, users.username

            FROM artists

            JOIN users
                ON artists.user_id = users.id

            WHERE artists.available = 1

            AND artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

            ORDER BY artists.created_at DESC,
                     artists.user_id DESC

            LIMIT 1 OFFSET ?

        """, (index,)) as cursor:

            artist = await cursor.fetchone()

        return artist, total

async def search_artists_page(
    index=0,
    nickname=None,
    style=None,
    max_price=None
):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        await db.create_function(
            "casefold",
            1,
            lambda text: (text or "").casefold()
        )

        await db.create_function(
            "has_style",
            2,
            lambda styles, target: int(
                (target or "").casefold() in [
                    item.strip().casefold()
                    for item in (styles or "").split(",")
                ]
            )
        )

        conditions = [
            "artists.available = 1",

            """artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )"""
        ]

        params = []

        if nickname:

            conditions.append(
                "instr(casefold(artists.nickname), ?) > 0"
            )

            params.append(nickname.casefold())

        if style:

            conditions.append(
                "has_style(artists.style, ?) = 1"
            )

            params.append(style)

        if max_price is not None:

            conditions.append(
                "artists.price <= ?"
            )

            params.append(max_price)

        where_clause = " AND ".join(conditions)

        await db.execute("BEGIN")

        async with db.execute(f"""
            SELECT COUNT(*)

            FROM artists

            JOIN users
                ON artists.user_id = users.id

            WHERE {where_clause}

        """, params) as cursor:

            total = (await cursor.fetchone())[0]

        if not 0 <= index < total:

            return None, total

        async with db.execute(f"""
            SELECT artists.*, users.username

            FROM artists

            JOIN users
                ON artists.user_id = users.id

            WHERE {where_clause}

            ORDER BY artists.created_at DESC,
                     artists.user_id DESC

            LIMIT 1 OFFSET ?

        """, (*params, index)) as cursor:

            artist = await cursor.fetchone()

        return artist, total

async def get_gallery_page(
    index=0,
    sort="new",
    style=None,
    artwork_id=None
):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        await db.create_function(
            "has_style",
            2,
            lambda styles, target: int(
                (target or "").casefold() in [
                    item.strip().casefold()
                    for item in (styles or "").split(",")
                ]
            )
        )

        conditions = [
            """portfolio.user_id NOT IN (
                SELECT user_id FROM banned_users
            )"""
        ]

        params = []

        if style:

            conditions.append(
                "has_style(artists.style, ?) = 1"
            )

            params.append(style)

        where_clause = " AND ".join(conditions)

        order_clause = (
            "likes_count DESC, id DESC"
            if sort == "popular"
            else "id DESC"
        )

        await db.execute("BEGIN")

        async with db.execute(f"""
            SELECT COUNT(*)

            FROM portfolio

            JOIN artists
                ON portfolio.user_id = artists.user_id

            WHERE {where_clause}

        """, params) as cursor:

            total = (await cursor.fetchone())[0]

        if artwork_id is None:

            if not 0 <= index < total:

                return None, total, index

            async with db.execute(f"""
                SELECT portfolio.*,
                       artists.nickname,
                       artists.style,

                       (
                           SELECT COUNT(*)
                           FROM likes
                           WHERE artwork_id = portfolio.id
                       ) AS likes_count

                FROM portfolio

                JOIN artists
                    ON portfolio.user_id = artists.user_id

                WHERE {where_clause}

                ORDER BY {order_clause}

                LIMIT 1 OFFSET ?

            """, (*params, index)) as cursor:

                work = await cursor.fetchone()

            return work, total, index

        async with db.execute(f"""
            WITH gallery AS (

                SELECT portfolio.*,
                       artists.nickname,
                       artists.style,

                       (
                           SELECT COUNT(*)
                           FROM likes
                           WHERE artwork_id = portfolio.id
                       ) AS likes_count

                FROM portfolio

                JOIN artists
                    ON portfolio.user_id = artists.user_id

                WHERE {where_clause}
            ),

            ranked AS (

                SELECT gallery.*,

                       ROW_NUMBER() OVER (
                           ORDER BY {order_clause}
                       ) - 1 AS position

                FROM gallery
            )

            SELECT *
            FROM ranked
            WHERE id = ?

        """, (*params, artwork_id)) as cursor:

            work = await cursor.fetchone()

        if work is None:

            return None, total, index

        return work, total, work["position"]

async def get_available_artist(artist_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT artists.*, users.username

            FROM artists

            JOIN users
                ON artists.user_id = users.id

            WHERE artists.user_id = ?
            AND artists.available = 1

            AND artists.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (artist_id,)) as cursor:

            return await cursor.fetchone()

async def get_random_gallery_ids(style=None):

    async with get_db() as db:

        await db.create_function(
            "has_style",
            2,
            lambda styles, target: int(
                (target or "").casefold() in [
                    item.strip().casefold()
                    for item in (styles or "").split(",")
                ]
            )
        )

        async with db.execute("""
            SELECT portfolio.id,
                   portfolio.user_id

            FROM portfolio

            JOIN artists
                ON portfolio.user_id = artists.user_id

            WHERE portfolio.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

            AND (
                ? IS NULL
                OR has_style(artists.style, ?) = 1
            )

        """, (style, style)) as cursor:

            return await cursor.fetchall()

async def get_random_gallery_work(artwork_id):

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT portfolio.*,
                   artists.nickname,
                   artists.style,

                   (
                       SELECT COUNT(*)
                       FROM likes
                       WHERE artwork_id = portfolio.id
                   ) AS likes_count

            FROM portfolio

            JOIN artists
                ON portfolio.user_id = artists.user_id

            WHERE portfolio.id = ?

            AND portfolio.user_id NOT IN (
                SELECT user_id FROM banned_users
            )

        """, (artwork_id,)) as cursor:

            return await cursor.fetchone()

async def delete_artist_profile(user_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT 1 FROM artists
            WHERE user_id = ?
            AND is_deleted = 0
        """, (user_id,)) as cursor:

            artist = await cursor.fetchone()

        if not artist:

            await db.rollback()
            return "not_found"

        # Проверяем активные сделки художника
        async with db.execute("""
            SELECT 1
            FROM applications

            JOIN orders
                ON applications.order_id = orders.id

            WHERE applications.artist_id = ?
            AND applications.status = 'accepted'
            AND orders.status IN (
                'assigned',
                'in_progress',
                'submitted'
            )

            LIMIT 1

        """, (user_id,)) as cursor:

            active_deal = await cursor.fetchone()

        if active_deal:

            await db.rollback()
            return "active_deals"

        # Удаляем лайки на рисунках
        await db.execute("""
            DELETE FROM likes

            WHERE artwork_id IN (
                SELECT id FROM portfolio
                WHERE user_id = ?
            )

        """, (user_id,))

        # Удаляем портфолио
        await db.execute("""
            DELETE FROM portfolio
            WHERE user_id = ?
        """, (user_id,))

        # Удаляем анкету из избранного
        await db.execute("""
            DELETE FROM favorites
            WHERE artist_id = ?
        """, (user_id,))

        # Закрываем ожидающие отклики
        await db.execute("""
            UPDATE applications
            SET status = 'rejected'

            WHERE artist_id = ?
            AND status = 'pending'

        """, (user_id,))

        # Скрываем профиль
        await db.execute("""
            UPDATE artists

            SET is_deleted = 1,
                available = 0

            WHERE user_id = ?

        """, (user_id,))

        await db.commit()

        return "deleted"

async def delete_user_order(order_id, user_id):

    async with get_db() as db:

        await db.execute("BEGIN IMMEDIATE")

        async with db.execute("""
            SELECT status FROM orders

            WHERE id = ?
            AND user_id = ?
            AND hidden_by_owner = 0

        """, (order_id, user_id)) as cursor:

            order = await cursor.fetchone()

        if order is None:

            await db.rollback()
            return None

        status = order[0]

        if status not in (
            "open",
            "closed",
            "completed",
            "cancelled"
        ):

            await db.rollback()
            return None

        notified_artists = []

        if status in ("open", "closed"):

            async with db.execute("""
                SELECT artist_id
                FROM applications

                WHERE order_id = ?
                AND status = 'pending'

            """, (order_id,)) as cursor:

                rows = await cursor.fetchall()

            notified_artists = [
                row[0] for row in rows
            ]

            await db.execute("""
                UPDATE applications
                SET status = 'rejected'

                WHERE order_id = ?
                AND status = 'pending'

            """, (order_id,))

            await db.execute("""
                UPDATE orders

                SET status = 'deleted',
                    hidden_by_owner = 1,
                    reference_id = NULL

                WHERE id = ?

            """, (order_id,))

        else:

            await db.execute("""
                UPDATE orders
                SET hidden_by_owner = 1
                WHERE id = ?
            """, (order_id,))

        await db.commit()

        return {
            "status": status,
            "artists": notified_artists
        }

async def add_admin_log(
    admin_id,
    action,
    target_id,
    details=None
):

    async with get_db() as db:

        await db.execute("""
            INSERT INTO admin_logs (
                admin_id,
                action,
                target_id,
                details
            )
            VALUES (?, ?, ?, ?)

        """, (
            admin_id,
            action,
            target_id,
            details
        ))

        await db.commit()


async def get_admin_logs():

    async with get_db() as db:

        db.row_factory = aiosqlite.Row

        async with db.execute("""
            SELECT *
            FROM admin_logs
            ORDER BY id DESC
            LIMIT 10

        """) as cursor:

            return await cursor.fetchall()