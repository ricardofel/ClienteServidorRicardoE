# Documentación

| Documento | Para qué sirve |
|---|---|
| [auditoria/](auditoria/) | Informe de los ADR con fecha y hora, en PDF y en Markdown |
| [INDICE.md](INDICE.md) | Los seis diagramas en una sola página |
| [decisiones-arquitectonicas.md](decisiones-arquitectonicas.md) | Qué se eligió, qué se descartó y qué cuesta cada elección |
| [specs/](specs/) | El plan con el que se construyó Casilleros |
| [arquitectura.json](arquitectura.json) | Los datos de los que salen los diagramas |

El trabajo se hizo en dos etapas. La primera fue el módulo Casilleros, y de ahí son las specs y los diagramas. La segunda añadió cinco módulos, la API, el inicio de sesión y la auditoría. Esa no tiene specs: sus reglas están en [config/openapi.json](../config/openapi.json) y sus motivos en las decisiones 4 a 7.

## Specs de Casilleros

Se escribieron antes de programar y se dejaron como estaban. Por eso hablan en futuro.

1. [Levantar el gimnasio en dos nodos](specs/01-dos-nodos.md)
2. [Base de datos y modelos](specs/02-base-de-datos-y-modelos.md)
3. [Registrar, editar y eliminar casilleros](specs/03-registrar-casilleros.md)
4. [Asignar y liberar casilleros](specs/04-asignar-y-liberar.md)
5. [Pipeline y entrega](specs/05-pipeline-y-entrega.md)

## Cómo leer los diagramas

Cada uno tiene su archivo de draw.io en la carpeta de su vista y su imagen en [img/](img/).

| Vista | Qué hay |
|---|---|
| [01-vista-logica](01-vista-logica/) | Clases de Casilleros |
| [02-vista-procesos](02-vista-procesos/) | Actividades: asignar y liberar un casillero |
| [04-vista-fisica](04-vista-fisica/) | Despliegue de los dos nodos |
| [05-escenarios](05-escenarios/) | Casos de uso del sistema, casos de uso de Casilleros y secuencia de la asignación |

La numeración salta la 03, la vista de desarrollo, porque la tarea no la pedía.

Ninguno se actualizó con la ampliación. El de despliegue sigue siendo exacto. En los otros faltan los módulos nuevos, y donde aparece `TokenFormulario` hay un cambio: ese token se guardaba en una sesión de PHP y ahora se calcula con una firma.

Están en español y el código en inglés, como venía en el proyecto base:

| En los diagramas | En el código |
|---|---|
| `ControladorCasillero` | `controllers/LockerController.php` |
| `Casillero` | `models/Locker.php` |
| `AsignaciónCasillero` | `models/LockerAssignment.php` |
| `Miembro` | `models/Member.php` |
| `TokenFormulario` | `config/Csrf.php` |
| `BaseDeDatos` | `config/database.php` |

| Operación del controlador | Acción en la ruta |
|---|---|
| `listar`, `nuevo`, `guardar` | `index`, `create`, `store` |
| `editar`, `actualizar`, `eliminar` | `edit`, `update`, `delete` |
| `asignar`, `guardarAsignación` | `assign`, `storeAssignment` |
| `liberar`, `verHistorial` | `release`, `history` |

Para cambiar un diagrama se edita `arquitectura.json` y, desde esta carpeta, se corre:

```
python herramientas/construir.py
```

Los `.drawio` se generan de nuevo, así que lo que hayas movido a mano se pierde.
