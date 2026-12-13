# Spec 4. Asignar y liberar casilleros

Es lo que hace útil al módulo. Sin esto solo tendríamos una lista de números.

El diagrama de actividades muestra el recorrido completo y el de secuencia entra al detalle de la asignación.

## Qué hay que hacer

Se agregan estas acciones al mismo `LockerController`:

| Acción | Método | Qué hace |
|---|---|---|
| `assign` | GET | Abre el formulario para elegir al miembro |
| `storeAssignment` | POST | Guarda la asignación |
| `release` | POST | Libera el casillero |
| `history` | GET | Muestra quién lo ha usado |

Y dos vistas más en `views/lockers/`: `assign.php` y `history.php`.

**Asignar.** El formulario solo ofrece miembros activos que no tengan casillero. Puede pasar que, mientras el administrador elige, alguien más ocupe ese casillero. En ese caso la base rechaza la segunda asignación y mostramos que ya no está disponible.

**Liberar.** Pide confirmación, guarda la fecha y el casillero vuelve a quedar disponible.

**Historial.** Miembro, fecha en que lo recibió y fecha en que lo dejó, del más reciente al más antiguo. Si hoy nos quedamos sin tiempo, esto es lo primero que dejamos fuera, porque nada depende de esa pantalla.

## Cómo sabemos que quedó

- Asignamos un casillero y en la lista aparece ocupado, con el nombre del miembro.
- Ese miembro ya no sale al intentar asignar otro.
- Con el mismo formulario abierto en dos pestañas, la segunda recibe el aviso de que ya no está disponible.
- Al liberarlo vuelve a estar disponible y el uso queda en el historial.
