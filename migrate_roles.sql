USE organ_link;

-- Add role-aware columns to the existing login table so each account
-- is tied to either an admin, a donor, or a receiver (patient).
ALTER TABLE login
    ADD COLUMN role VARCHAR(20) NOT NULL DEFAULT 'admin',
    ADD COLUMN user_id INT NULL;

-- Make sure the bootstrap admin row gets the admin role.
UPDATE login SET role = 'admin', user_id = NULL WHERE username = 'admin';

-- Messages table is used by the contact-admin flow but isn't part of
-- create_tables.sql, so make sure it exists.
CREATE TABLE IF NOT EXISTS Messages (
    message_id INT NOT NULL AUTO_INCREMENT,
    username VARCHAR(40) NOT NULL,
    message VARCHAR(500) NOT NULL,
    PRIMARY KEY (message_id)
);

-- Seed a default organization and doctor so brand-new donors/receivers
-- always have something to attach to if the admin hasn't set them up yet.
INSERT IGNORE INTO Organization VALUES (1, 'General Hospital', 'Default City', 1);
INSERT IGNORE INTO Doctor VALUES (1, 'Default Doctor', 'General', 1);
