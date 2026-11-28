-- Phase 2 additions. These tables do not touch the original star schema.

CREATE TABLE retail_invoices (
    order_id     VARCHAR(20) PRIMARY KEY,
    customer_id  VARCHAR(20) NOT NULL,
    order_date   DATE NOT NULL,
    country      VARCHAR(60),
    quantity     INTEGER NOT NULL,
    n_items      INTEGER NOT NULL,
    sales_gbp    NUMERIC(14,2) NOT NULL
);
CREATE INDEX idx_retail_customer ON retail_invoices(customer_id);
CREATE INDEX idx_retail_date ON retail_invoices(order_date);

CREATE TABLE rfm_segments (
    customer_id   VARCHAR(20) PRIMARY KEY,
    recency_days  INTEGER NOT NULL,
    frequency     INTEGER NOT NULL,
    monetary_gbp  NUMERIC(14,2) NOT NULL,
    segment_name  VARCHAR(40) NOT NULL
);

CREATE TABLE walmart_weekly (
    store_id          INTEGER NOT NULL,
    week_date         DATE NOT NULL,
    weekly_sales_usd  NUMERIC(14,2) NOT NULL,
    holiday_flag      INTEGER NOT NULL,
    temperature       NUMERIC(6,2),
    fuel_price        NUMERIC(6,3),
    cpi               NUMERIC(10,4),
    unemployment      NUMERIC(6,3),
    PRIMARY KEY (store_id, week_date)
);