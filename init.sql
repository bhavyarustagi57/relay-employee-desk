CREATE TABLE balances(employee text PRIMARY KEY, allowance int NOT NULL, used int NOT NULL CHECK (used BETWEEN 0 AND allowance));
INSERT INTO balances VALUES ('E102', 20, 8), ('E103', 20, 14);
CREATE ROLE desk_reader LOGIN PASSWORD 'demo-reader';
CREATE VIEW my_balance AS SELECT allowance-used AS remaining FROM balances WHERE employee='E102';
GRANT SELECT ON my_balance TO desk_reader;
