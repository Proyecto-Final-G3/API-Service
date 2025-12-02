
CREATE TABLE IF NOT EXISTS transactions (
  id SERIAL PRIMARY KEY,
  "user" VARCHAR(150) NOT NULL,
  date DATE NOT NULL,
  type VARCHAR(20) NOT NULL,
  category VARCHAR(200) NOT NULL,
  amount NUMERIC(12,2) NOT NULL,
  description TEXT
);
