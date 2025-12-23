-- Create database if it doesn't exist
IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'ChatAppDB')
BEGIN
    CREATE DATABASE ChatAppDB;
END
GO

USE ChatAppDB;
GO

-- Note: The tables will be created automatically by SQLAlchemy when you run the application
-- This script is just for creating the database

-- Verify database creation
SELECT name, database_id, create_date
FROM sys.databases
WHERE name = 'ChatAppDB';
GO

