# Documentación del módulo Casilleros

Aquí está lo que vamos a construir, por qué y cómo se ve en diagramas.

## Las specs

Van en orden, porque cada una necesita la anterior.

1. [Levantar el gimnasio en dos nodos](specs/01-dos-nodos.md)
2. [Base de datos y modelos](specs/02-base-de-datos-y-modelos.md)
3. [Registrar, editar y eliminar casilleros](specs/03-registrar-casilleros.md)
4. [Asignar y liberar casilleros](specs/04-asignar-y-liberar.md)
5. [Pipeline y entrega](specs/05-pipeline-y-entrega.md)

Las decisiones de fondo están explicadas en [decisiones-arquitectonicas.md](decisiones-arquitectonicas.md).

No entran el inicio de sesión, los cobros por casillero ni el módulo Instructores, que en el repositorio está a medias.

## Los diagramas

Se ven todos juntos en [INDICE.md](INDICE.md). Cuatro hablan solo del módulo Casilleros: casos de uso específico, clases, actividades y secuencia. El de casos de uso general y el de despliegue muestran el sistema completo, porque sirven para ubicar el módulo y porque la aplicación se levanta entera.

Los diagramas están en español y el código en inglés, que es como viene el proyecto del docente. Esta es la equivalencia:

| En los diagramas | En el código |
|---|---|
| `ControladorCasillero` | `controllers/LockerController.php` |
| `Casillero` | `models/Locker.php` |
| `AsignaciónCasillero` | `models/LockerAssignment.php` |
| `Miembro` | `models/Member.php` (ya existía) |
| `TokenFormulario` | `config/Csrf.php` |
| `BaseDeDatos` | `config/database.php` (ya existía) |

| Operación del controlador | Acción en la ruta |
|---|---|
| `listar`, `nuevo`, `guardar` | `index`, `create`, `store` |
| `editar`, `actualizar`, `eliminar` | `edit`, `update`, `delete` |
| `asignar`, `guardarAsignación` | `assign`, `storeAssignment` |
| `liberar`, `verHistorial` | `release`, `history` |

## Si hay que cambiar un diagrama

El contenido de todos sale de `arquitectura.json`. Se edita ese archivo y se corre:

```
python herramientas/construir.py
```

Eso vuelve a generar los `.drawio` y sus imágenes, así que cualquier cambio hecho a mano en draw.io se pierde.
