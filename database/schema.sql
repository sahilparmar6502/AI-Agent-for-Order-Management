CREATE DATABASE IF NOT EXISTS order_management;
USE order_management;

CREATE TABLE IF NOT EXISTS products (
    sku VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    quantity_in_stock INT NOT NULL DEFAULT 0,
    CHECK (quantity_in_stock >= 0)
);

INSERT INTO products (sku, name, quantity_in_stock) VALUES
    ('WM-001', 'Wireless Mouse', 25),
    ('KB-001', 'Mechanical Keyboard', 0),
    ('HD-001', 'USB-C Hub', 12)
ON DUPLICATE KEY UPDATE
    name = VALUES(name),
    quantity_in_stock = VALUES(quantity_in_stock);
