-- MySQL 8+: create a dedicated portfolio database. Never drops existing data.
CREATE DATABASE IF NOT EXISTS retail_portfolio CHARACTER SET utf8mb4 COLLATE utf8mb4_bin;
USE retail_portfolio;
CREATE TABLE IF NOT EXISTS fact_transactions (
    line_id BIGINT PRIMARY KEY,
    invoice_no VARCHAR(32) NOT NULL,
    stock_code VARCHAR(32) NOT NULL,
    description VARCHAR(512),
    quantity BIGINT NOT NULL,
    invoice_date DATETIME NOT NULL,
    date DATE NOT NULL,
    month CHAR(7) NOT NULL,
    unit_price_1e4 BIGINT NOT NULL,
    customer_id VARCHAR(32),
    country VARCHAR(100) NOT NULL,
    line_type VARCHAR(8) NOT NULL,
    cancel_flag TINYINT NOT NULL,
    value_1e4 BIGINT NOT NULL,
    high_value_flag TINYINT NOT NULL,
    CHECK(quantity <> 0),
    CHECK(unit_price_1e4 > 0),
    CHECK(value_1e4 = quantity * unit_price_1e4),
    CHECK((line_type='positive' AND quantity>0) OR (line_type='negative' AND quantity<0)),
    CHECK(cancel_flag IN (0,1)),
    CHECK(high_value_flag IN (0,1)),
    INDEX idx_month_type(month,line_type),
    INDEX idx_country(country),
    INDEX idx_stock(stock_code),
    INDEX idx_customer(customer_id,invoice_no)
);

CREATE TABLE IF NOT EXISTS dim_date (
    date DATE PRIMARY KEY,
    year SMALLINT NOT NULL,
    month_number TINYINT NOT NULL,
    month CHAR(7) NOT NULL
);
