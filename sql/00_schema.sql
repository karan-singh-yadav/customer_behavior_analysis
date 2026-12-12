-- =============================================================================
-- 00_schema.sql  |  PostgreSQL schema for BehavioPredict
-- Rebuilds the base tables (idempotent). Data is loaded by `behaviopredict.db`.
--
-- Model (small star schema around one fact table):
--   customer (fact: one row = one purchase by one distinct customer)
--     -> dim_product   (item_purchased -> category)
--     -> dim_geography (state -> U.S. Census region / division)
--
-- The fact table keeps the original name `customer` so earlier queries and the
-- existing Power BI connection keep working.
-- =============================================================================
DROP VIEW  IF EXISTS vw_purchase_enriched CASCADE;
DROP TABLE IF EXISTS customer      CASCADE;
DROP TABLE IF EXISTS dim_product   CASCADE;
DROP TABLE IF EXISTS dim_geography CASCADE;

CREATE TABLE dim_geography (
    state    VARCHAR(40) PRIMARY KEY,
    region   VARCHAR(20) NOT NULL,
    division VARCHAR(30) NOT NULL
);

CREATE TABLE dim_product (
    item_purchased VARCHAR(40) PRIMARY KEY,
    category       VARCHAR(40) NOT NULL
);

CREATE TABLE customer (
    customer_id             INTEGER      PRIMARY KEY,
    age                     SMALLINT     NOT NULL CHECK (age BETWEEN 0 AND 120),
    gender                  VARCHAR(10)  NOT NULL,
    item_purchased          VARCHAR(40)  NOT NULL REFERENCES dim_product (item_purchased),
    category                VARCHAR(40)  NOT NULL,
    purchase_amount         NUMERIC(10,2) NOT NULL CHECK (purchase_amount > 0),
    location                VARCHAR(40)  NOT NULL REFERENCES dim_geography (state),
    size                    VARCHAR(5)   NOT NULL,
    color                   VARCHAR(30)  NOT NULL,
    season                  VARCHAR(10)  NOT NULL,
    review_rating           NUMERIC(3,1) CHECK (review_rating BETWEEN 1 AND 5),
    review_rating_imputed   BOOLEAN      NOT NULL DEFAULT FALSE,
    subscription_status     VARCHAR(3)   NOT NULL CHECK (subscription_status IN ('Yes','No')),
    shipping_type           VARCHAR(30)  NOT NULL,
    discount_applied        VARCHAR(3)   NOT NULL CHECK (discount_applied IN ('Yes','No')),
    previous_purchases      INTEGER      NOT NULL CHECK (previous_purchases >= 0),
    payment_method          VARCHAR(30)  NOT NULL,
    frequency_of_purchases  VARCHAR(30)  NOT NULL,
    age_group               VARCHAR(20)  NOT NULL,
    purchase_frequency_days INTEGER      NOT NULL
);

CREATE INDEX idx_customer_category ON customer (category);
CREATE INDEX idx_customer_item     ON customer (item_purchased);
CREATE INDEX idx_customer_location ON customer (location);
CREATE INDEX idx_customer_season   ON customer (season);
