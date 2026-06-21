"""MySQL 数据库连接管理"""
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "12345678",
    "database": "software_analyzer",
}


def get_connection():
    """获取数据库连接"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        print(f"[DB] 数据库连接失败: {e}")
        return None


def test_connection():
    """测试连接"""
    conn = get_connection()
    if not conn:
        return
    print(f"[DB] 连接成功! MySQL 版本: {conn.server_version}")
    print(f"[DB] 数据库: {DB_CONFIG['database']}")
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = cursor.fetchall()
    print(f"[DB] 表数量: {len(tables)}")
    for t in tables:
        cursor.execute(f"SELECT COUNT(*) FROM {t[0]}")
        count = cursor.fetchone()[0]
        print(f"  - {t[0]}: {count} 条")
    cursor.close()
    conn.close()


if __name__ == "__main__":
    test_connection()
