# Spec 2. Base de datos y modelos

Son los pasos 1 y 2 de `GUIA_ESTUDIANTE.md`: primero la tabla, después el modelo.

## Las reglas del módulo

- El número del casillero no se repite. Puede llevar letras, números y guion, hasta 10 caracteres.
- Un casillero puede estar disponible, ocupado o en mantenimiento.
- Cada miembro tiene un casillero a la vez como máximo, y solo se le asigna si está activo.
- Un casillero ocupado no se borra ni se manda a mantenimiento. Primero hay que liberarlo.
- Al liberar se guarda la fecha, para saber después quién lo tuvo.
- Si se borra un miembro, se borran también sus asignaciones. Hoy pasa igual con sus pagos.

## Las tablas

Van al final de `database/schema.sql`, como dice la guía:

```sql
CREATE TABLE IF NOT EXISTS lockers (
    id SERIAL PRIMARY KEY,
    number VARCHAR(10) UNIQUE NOT NULL,
    location VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'maintenance')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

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
```

El estado "ocupado" no se guarda en ninguna columna. Un casillero está ocupado cuando tiene una asignación sin fecha de liberación. Los dos índices del final hacen que la propia base rechace un casillero repetido, incluso si dos personas le dan a "Asignar" al mismo tiempo.

También metemos cinco casilleros de ejemplo, uno en mantenimiento, con `ON CONFLICT DO NOTHING` para poder correr el script varias veces.

## Los modelos

`models/Locker.php` se copia del estilo de `Member.php`: listar, buscar por id, crear, actualizar, eliminar y revisar si el número ya existe.

`models/LockerAssignment.php` se encarga de asignar, liberar, traer el historial y listar a los miembros que pueden recibir casillero.

Todas las consultas que reciben datos van con `prepare()`.

## Cómo sabemos que quedó

Escribimos `tests/LockerTest.php` y tiene que pasar completo. Prueba que:

1. Un número repetido se detecta.
2. Asignar un casillero disponible lo deja ocupado.
3. Ese mismo casillero no se puede asignar otra vez.
4. Un miembro que ya tiene casillero no recibe otro.
5. Un miembro inactivo tampoco.
6. Un casillero ocupado no se borra ni pasa a mantenimiento.
7. Al liberarlo queda disponible y el historial sigue ahí.
