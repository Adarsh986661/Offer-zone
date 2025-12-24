
"""
Persist scraped Amazon laptop data into a MySQL database.

This script imports the scraping logic from `Amazon_data_scaraper`,
runs the scraper, and bulk-inserts the resulting rows into a MySQL table
using `mysql-connector-python`.

Usage:
- Configure MySQL connection parameters (host, user, password, db, table).
- Run the script to create the table if it does not exist and insert data.
"""


from Amazon_data_scaraper import scrape_all_pages, START_URL
import mysql.connector

def write_to_mysql(rows, host, user, password, db, table ):

    """
    Insert a list of laptop records into a MySQL table.

    Parameters
    ----------
    rows : list[dict]
        List of dictionaries returned by `scrape_all_pages`, where keys
        match the column names (name, brand, ram, processor, description,
        image_url, price, rating, products_sold).
    host : str
        MySQL server host name or IP (e.g., 'localhost').
    user : str
        MySQL username.
    password : str
        MySQL user password.
    db : str
        Target database name.
    table : str
        Target table name where data will be inserted.

    Behavior
    --------
    - Creates the table if it does not already exist.
    - Uses `executemany` for bulk insert.
    - Commits the transaction and closes the connection.
    """


    if not rows:

        print("No data to insert into MySQL.")

        return

    conn = mysql.connector.connect(host = host, user = user, password = password, database = db)

    cur = conn.cursor()

    create_table = f"""
                    CREATE TABLE IF NOT EXISTS {table}
                            (
                                id INT AUTO_INCREMENT PRIMARY KEY,
                                name VARCHAR(255),
                                brand VARCHAR(100),
                                ram VARCHAR(50),
                                processor VARCHAR(255),
                                description TEXT,
                                image_url TEXT,
                                price VARCHAR(50),
                                rating VARCHAR(50),
                                products_sold VARCHAR(50)
                            );
                    """

    cur.execute(create_table)

    insert_data = f"""
                    INSERT INTO {table}
                    (name, brand, ram, processor, description, image_url, price, rating, products_sold)
                    VALUES (%(name)s, %(brand)s, %(ram)s, %(processor)s,  %(description)s, %(image_url)s, %(price)s, %(rating)s, %(products_sold)s);
                    """

    cur.executemany(insert_data, rows)

    conn.commit()

    print(f"Inserted {cur.rowcount} rows into {table}")

    cur.close()

    conn.close()

data = scrape_all_pages(START_URL)

write_to_mysql(
            data,
            host = 'localhost',
            user = 'root',
            password = 'Gprec@321',
            db = 'laptop_scraper_db',
            table = 'amazon_laptops',
            )

