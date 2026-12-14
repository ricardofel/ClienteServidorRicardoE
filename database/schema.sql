-- Script de creación de base de datos para el sistema de Gimnasio
-- Este script crea las tablas en el SERVIDOR de base de datos PostgreSQL

-- Crear base de datos (ejecutar como superusuario)
-- CREATE DATABASE gimnasio_db;
-- \c gimnasio_db;

-- Tabla de Miembros
CREATE TABLE IF NOT EXISTS members (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    registration_date DATE NOT NULL DEFAULT CURRENT_DATE,
    status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'inactive', 'suspended')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Clases
CREATE TABLE IF NOT EXISTS classes (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    instructor VARCHAR(100) NOT NULL,
    schedule_time TIME NOT NULL,
    schedule_days VARCHAR(50) NOT NULL, -- Ej: 'Lunes, Miércoles, Viernes'
    capacity INTEGER NOT NULL CHECK (capacity > 0),
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Tipos de Membresía
CREATE TABLE IF NOT EXISTS membership_types (
    id SERIAL PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE,
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    duration_days INTEGER NOT NULL CHECK (duration_days > 0),
    description TEXT
);

-- Tabla de Pagos
CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    membership_type_id INTEGER NOT NULL REFERENCES membership_types(id),
    amount DECIMAL(10, 2) NOT NULL CHECK (amount >= 0),
    payment_date DATE NOT NULL DEFAULT CURRENT_DATE,
    payment_method VARCHAR(50) DEFAULT 'cash' CHECK (payment_method IN ('cash', 'card', 'transfer')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Insertar datos de ejemplo para tipos de membresía
INSERT INTO membership_types (name, price, duration_days, description) VALUES
    ('Mensual', 50.00, 30, 'Membresía mensual estándar'),
    ('Trimestral', 135.00, 90, 'Membresía trimestral con descuento'),
    ('Anual', 500.00, 365, 'Membresía anual con máximo descuento')
ON CONFLICT (name) DO NOTHING;

-- Insertar datos de ejemplo
INSERT INTO members (name, email, phone, registration_date) VALUES
    ('Juan Pérez', 'juan.perez@email.com', '0987654321', '2024-01-15'),
    ('María García', 'maria.garcia@email.com', '0987654322', '2024-02-20'),
    ('Carlos López', 'carlos.lopez@email.com', '0987654323', '2024-03-10')
ON CONFLICT (email) DO NOTHING;

INSERT INTO classes (name, instructor, schedule_time, schedule_days, capacity, description) VALUES
    ('Yoga Matutino', 'Ana Martínez', '08:00:00', 'Lunes, Miércoles, Viernes', 20, 'Clase de yoga para principiantes'),
    ('CrossFit', 'Pedro Rodríguez', '18:00:00', 'Martes, Jueves, Sábado', 15, 'Entrenamiento de alta intensidad'),
    ('Pilates', 'Laura Sánchez', '10:00:00', 'Lunes, Miércoles, Viernes', 18, 'Clase de pilates para fortalecimiento')
ON CONFLICT DO NOTHING;

-- Tabla de Casilleros
CREATE TABLE IF NOT EXISTS lockers (
    id SERIAL PRIMARY KEY,
    number VARCHAR(10) UNIQUE NOT NULL,
    location VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'maintenance')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabla de Asignaciones de Casilleros
-- Un casillero está ocupado cuando tiene una asignación sin fecha de liberación (released_at vacío)
CREATE TABLE IF NOT EXISTS locker_assignments (
    id SERIAL PRIMARY KEY,
    locker_id INTEGER NOT NULL REFERENCES lockers(id) ON DELETE CASCADE,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    released_at TIMESTAMP
);

-- Una sola asignación activa por casillero y por miembro
CREATE UNIQUE INDEX IF NOT EXISTS uq_locker_active ON locker_assignments (locker_id) WHERE released_at IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_member_active ON locker_assignments (member_id) WHERE released_at IS NULL;

-- Insertar datos de ejemplo para casilleros
INSERT INTO lockers (number, location, status) VALUES
    ('A-01', 'Vestuario de hombres', 'active'),
    ('A-02', 'Vestuario de hombres', 'active'),
    ('B-01', 'Vestuario de mujeres', 'active'),
    ('B-02', 'Vestuario de mujeres', 'maintenance'),
    ('C-01', 'Pasillo principal', 'active')
ON CONFLICT (number) DO NOTHING;

-- ===== Ampliación: Servicios, Rutinas, Alimentación, Accesos y Productos =====

-- Tabla de Servicios
CREATE TABLE IF NOT EXISTS services (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description VARCHAR(300),
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes > 0),
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'inactive')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tablas de Rutinas y sus ejercicios
CREATE TABLE IF NOT EXISTS routines (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    goal VARCHAR(20) NOT NULL CHECK (goal IN ('strength', 'weight_loss', 'endurance', 'flexibility')),
    level VARCHAR(20) NOT NULL CHECK (level IN ('beginner', 'intermediate', 'advanced')),
    notes VARCHAR(300),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS routine_exercises (
    id SERIAL PRIMARY KEY,
    routine_id INTEGER NOT NULL REFERENCES routines(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    sets INTEGER NOT NULL CHECK (sets > 0),
    reps INTEGER NOT NULL CHECK (reps > 0),
    rest_seconds INTEGER NOT NULL CHECK (rest_seconds >= 0),
    UNIQUE (routine_id, name)
);

-- Tablas de Alimentación: un plan por miembro y sus comidas de la semana
CREATE TABLE IF NOT EXISTS meal_plans (
    id SERIAL PRIMARY KEY,
    member_id INTEGER UNIQUE NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    name VARCHAR(100) NOT NULL,
    goal VARCHAR(20) NOT NULL CHECK (goal IN ('lose_weight', 'maintain', 'gain_muscle')),
    daily_calories INTEGER NOT NULL CHECK (daily_calories > 0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS meals (
    id SERIAL PRIMARY KEY,
    meal_plan_id INTEGER NOT NULL REFERENCES meal_plans(id) ON DELETE CASCADE,
    day VARCHAR(10) NOT NULL CHECK (day IN ('monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday')),
    meal_type VARCHAR(10) NOT NULL CHECK (meal_type IN ('breakfast', 'lunch', 'dinner', 'snack')),
    description VARCHAR(200) NOT NULL,
    calories INTEGER NOT NULL CHECK (calories >= 0),
    UNIQUE (meal_plan_id, day, meal_type)
);

-- Tabla de Accesos. El miembro está dentro mientras no tenga hora de salida
CREATE TABLE IF NOT EXISTS accesses (
    id SERIAL PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    entered_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    exited_at TIMESTAMP
);
-- Nadie puede entrar dos veces sin haber salido
CREATE UNIQUE INDEX IF NOT EXISTS uq_access_inside ON accesses (member_id) WHERE exited_at IS NULL;

-- Tablas de Productos. Las existencias nunca bajan de cero
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    code VARCHAR(20) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    category VARCHAR(20) NOT NULL CHECK (category IN ('supplement', 'drink', 'accessory', 'clothing')),
    price DECIMAL(10, 2) NOT NULL CHECK (price >= 0),
    stock INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS stock_movements (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    type VARCHAR(10) NOT NULL CHECK (type IN ('sale', 'restock')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Usuarios y tokens de renovación. De cada token solo se guarda su huella
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS refresh_tokens (
    token_hash CHAR(64) PRIMARY KEY,
    family CHAR(32) NOT NULL,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMP NOT NULL,
    used_at TIMESTAMP,
    revoked_at TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_refresh_family ON refresh_tokens (family);

-- Cambios que el SERVIDOR avisa en vivo al CLIENTE
CREATE TABLE IF NOT EXISTS events (
    id BIGSERIAL PRIMARY KEY,
    resource VARCHAR(40) NOT NULL,
    action VARCHAR(10) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE OR REPLACE FUNCTION record_event() RETURNS trigger AS $$
BEGIN
    INSERT INTO events (resource, action) VALUES (TG_ARGV[0], lower(TG_OP));
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS tr_event ON members;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON members FOR EACH ROW EXECUTE FUNCTION record_event('members');
DROP TRIGGER IF EXISTS tr_event ON classes;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON classes FOR EACH ROW EXECUTE FUNCTION record_event('classes');
DROP TRIGGER IF EXISTS tr_event ON payments;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON payments FOR EACH ROW EXECUTE FUNCTION record_event('payments');
DROP TRIGGER IF EXISTS tr_event ON lockers;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON lockers FOR EACH ROW EXECUTE FUNCTION record_event('lockers');
DROP TRIGGER IF EXISTS tr_event ON locker_assignments;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON locker_assignments FOR EACH ROW EXECUTE FUNCTION record_event('lockers');
DROP TRIGGER IF EXISTS tr_event ON services;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON services FOR EACH ROW EXECUTE FUNCTION record_event('services');
DROP TRIGGER IF EXISTS tr_event ON routines;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON routines FOR EACH ROW EXECUTE FUNCTION record_event('routines');
DROP TRIGGER IF EXISTS tr_event ON routine_exercises;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON routine_exercises FOR EACH ROW EXECUTE FUNCTION record_event('routines');
DROP TRIGGER IF EXISTS tr_event ON meal_plans;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON meal_plans FOR EACH ROW EXECUTE FUNCTION record_event('meal-plans');
DROP TRIGGER IF EXISTS tr_event ON meals;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON meals FOR EACH ROW EXECUTE FUNCTION record_event('meal-plans');
DROP TRIGGER IF EXISTS tr_event ON accesses;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON accesses FOR EACH ROW EXECUTE FUNCTION record_event('accesses');
DROP TRIGGER IF EXISTS tr_event ON products;
CREATE TRIGGER tr_event AFTER INSERT OR UPDATE OR DELETE ON products FOR EACH ROW EXECUTE FUNCTION record_event('products');

-- Datos de ejemplo de la ampliación
INSERT INTO services (name, description, price, duration_minutes, status) VALUES
    ('Entrenador personal', 'Sesión individual con un entrenador', 20.00, 60, 'active'),
    ('Masaje deportivo', 'Recuperación muscular después de entrenar', 25.50, 45, 'active'),
    ('Evaluación física', 'Medición de peso, grasa y resistencia', 15.00, 30, 'active')
ON CONFLICT (name) DO NOTHING;

INSERT INTO routines (name, goal, level, notes) VALUES
    ('Fuerza básica', 'strength', 'beginner', 'Tres días por semana'),
    ('Quema de grasa', 'weight_loss', 'intermediate', 'Descansos cortos')
ON CONFLICT (name) DO NOTHING;

INSERT INTO routine_exercises (routine_id, name, sets, reps, rest_seconds)
SELECT r.id, e.name, e.sets, e.reps, e.rest FROM routines r
JOIN (VALUES
    ('Fuerza básica', 'Sentadillas', 3, 12, 90),
    ('Fuerza básica', 'Press de banca', 3, 10, 90),
    ('Quema de grasa', 'Burpees', 4, 15, 30)
) AS e (routine, name, sets, reps, rest) ON e.routine = r.name
ON CONFLICT (routine_id, name) DO NOTHING;

INSERT INTO meal_plans (member_id, name, goal, daily_calories)
SELECT id, 'Plan de volumen', 'gain_muscle', 2800 FROM members WHERE email = 'juan.perez@email.com'
ON CONFLICT (member_id) DO NOTHING;

INSERT INTO meals (meal_plan_id, day, meal_type, description, calories)
SELECT p.id, v.day, v.type, v.description, v.calories FROM meal_plans p
JOIN members m ON m.id = p.member_id AND m.email = 'juan.perez@email.com'
CROSS JOIN (VALUES
    ('monday', 'breakfast', 'Avena con banano y huevos', 650),
    ('monday', 'lunch', 'Arroz, pollo y ensalada', 850),
    ('tuesday', 'breakfast', 'Tortilla de verduras y pan integral', 600)
) AS v (day, type, description, calories)
ON CONFLICT (meal_plan_id, day, meal_type) DO NOTHING;

INSERT INTO products (code, name, category, price, stock) VALUES
    ('PRO-001', 'Proteína de suero 1 kg', 'supplement', 35.00, 12),
    ('BEB-001', 'Agua 600 ml', 'drink', 0.75, 48),
    ('ACC-001', 'Guantes de entrenamiento', 'accessory', 12.50, 8)
ON CONFLICT (code) DO NOTHING;
