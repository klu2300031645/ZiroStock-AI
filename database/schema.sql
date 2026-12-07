CREATE DATABASE IF NOT EXISTS zirostock CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE zirostock;

CREATE TABLE IF NOT EXISTS stores (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(20) NOT NULL UNIQUE,
  name VARCHAR(100) NOT NULL,
  pincode VARCHAR(10) NOT NULL,
  city VARCHAR(80),
  active BOOLEAN DEFAULT TRUE,
  INDEX idx_store_code (code)
);

CREATE TABLE IF NOT EXISTS products (
  id INT AUTO_INCREMENT PRIMARY KEY,
  sku VARCHAR(30) NOT NULL UNIQUE,
  name VARCHAR(100) NOT NULL,
  unit VARCHAR(20) DEFAULT 'units'
);

CREATE TABLE IF NOT EXISTS inventory (
  id INT AUTO_INCREMENT PRIMARY KEY,
  store_id INT NOT NULL,
  product_id INT NOT NULL,
  on_hand INT NOT NULL,
  reserved INT DEFAULT 0,
  hourly_burn FLOAT NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (store_id) REFERENCES stores(id),
  FOREIGN KEY (product_id) REFERENCES products(id),
  UNIQUE KEY uq_store_product (store_id, product_id),
  INDEX idx_inventory_product (product_id)
);

CREATE TABLE IF NOT EXISTS routes (
  id INT AUTO_INCREMENT PRIMARY KEY,
  from_store_id INT NOT NULL,
  to_store_id INT NOT NULL,
  distance_km FLOAT NOT NULL,
  base_minutes INT NOT NULL,
  traffic_factor FLOAT DEFAULT 1.0,
  weather_factor FLOAT DEFAULT 1.0,
  FOREIGN KEY (from_store_id) REFERENCES stores(id),
  FOREIGN KEY (to_store_id) REFERENCES stores(id),
  UNIQUE KEY uq_route_pair (from_store_id, to_store_id)
);

CREATE TABLE IF NOT EXISTS vehicles (
  id INT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(30) NOT NULL UNIQUE,
  home_store_id INT NOT NULL,
  capacity_units INT NOT NULL,
  available BOOLEAN DEFAULT TRUE,
  FOREIGN KEY (home_store_id) REFERENCES stores(id)
);

CREATE TABLE IF NOT EXISTS transfers (
  id INT AUTO_INCREMENT PRIMARY KEY,
  transfer_code VARCHAR(40) NOT NULL UNIQUE,
  product_id INT NOT NULL,
  source_store_id INT NOT NULL,
  destination_store_id INT NOT NULL,
  quantity INT NOT NULL,
  distance_km FLOAT NOT NULL,
  eta_minutes INT NOT NULL,
  estimated_cost FLOAT NOT NULL,
  status VARCHAR(30) DEFAULT 'PROPOSED',
  reason TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (product_id) REFERENCES products(id),
  FOREIGN KEY (source_store_id) REFERENCES stores(id),
  FOREIGN KEY (destination_store_id) REFERENCES stores(id)
);

CREATE TABLE IF NOT EXISTS sync_events (
  id INT AUTO_INCREMENT PRIMARY KEY,
  store_id INT NOT NULL,
  product_id INT NOT NULL,
  action VARCHAR(40) NOT NULL,
  visible BOOLEAN NOT NULL,
  message TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (store_id) REFERENCES stores(id),
  FOREIGN KEY (product_id) REFERENCES products(id)
);
