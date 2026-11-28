# ENTREGABLE — Laboratorio 13

**Curso:** Desarrollo de Aplicaciones Empresariales  
**Tema:** El carrito revisado por pruebas  
**Tecnologías:** Python, Django, SQLite y pruebas automatizadas  
**Repositorio:** [Laboratorio 13](https://github.com/Alexis-Prieto/Laboratorio-13-Desarrollo-de-Aplicaciones-Empresariales)

## 1. Objetivo

Implementar un carrito de compras que respete las reglas de dinero, cantidades, existencias y cupones. Revisar la implementación generada por IA mediante pruebas automatizadas, auditoría y revisión del código.

## 2. Implementación realizada

- Agregar y retirar productos validando las cantidades.
- Controlar las existencias al agregar productos y realizar el checkout.
- Calcular subtotal, descuento, IGV y total con `Decimal` y `ROUND_HALF_UP`.
- Aplicar un solo cupón por carrito, sin acumular descuentos.
- Obtener los precios desde el catálogo del servidor e ignorar precios enviados por el cliente.
- Procesar el checkout, actualizar las existencias y vaciar el carrito.
- Revisar y corregir los cinco fallos del carrito de la IA.

### Archivos principales

| Archivo | Responsabilidad |
| --- | --- |
| `shop/cart_team.py` | Carrito del equipo. |
| `shop/cart_ai.py` | Carrito de la IA corregido. |
| `shop/domain.py` | Reglas y cálculos de referencia. |
| `shop/impl.py` | Selección de la implementación mediante `SHOP_MODE`. |
| `shop/views.py` | Peticiones de la API y sesiones. |
| `shop/audit.py` | Auditoría de los carritos declarados. |
| `shop/gate.py` | Criterios de aceptación o rechazo. |
| `shop/tests/` | Pruebas automatizadas. |
| `carts/` | Seis archivos JSON para la auditoría. |
| `AGENTS.md` | Contrato y preguntas de revisión del agente. |

## 3. Ejecución del proyecto

Comandos para PowerShell desde la raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_shop
python manage.py runserver
```

El comando `seed_shop` restablece el catálogo de prueba con ocho productos. El servidor local se utiliza en `http://127.0.0.1:8000/`.

## 4. Pruebas automatizadas

```powershell
$env:SHOP_MODE = "team"
python manage.py test

$env:SHOP_MODE = "ai"
python manage.py test

python manage.py duelo
```

Resultados registrados en el informe final:

| Grupo de pruebas | Equipo | IA corregida |
| --- | ---: | ---: |
| Líneas | 15/15 | 15/15 |
| Existencias | 10/10 | 10/10 |
| Totales | 10/10 | 10/10 |
| Cupones | 9/9 | 9/9 |
| API | 14/14 | 14/14 |
| Auditoría | 9/9 | 9/9 |
| **Total** | **67/67** | **67/67** |

Ambas implementaciones finalizaron con `OK` y cero pruebas fallidas. No se dispone del registro de fallos después de cada corrección individual.

## 5. Validación de la API

Se realizaron peticiones para agregar un Mousepad, aplicar el cupón `BIENVENIDA10`, realizar el checkout y comprobar que el carrito quedara vacío.

| Método | Ruta | Resultado |
| --- | --- | --- |
| POST | `/api/cart/items/` | Producto agregado. |
| POST | `/api/cart/coupon/` | Descuento aplicado. |
| POST | `/api/cart/checkout/` | Compra procesada. |
| GET | `/api/cart/` | Carrito vacío después del pago. |

### Cálculo del Mousepad con BIENVENIDA10

| Concepto | Cálculo | Importe |
| --- | --- | ---: |
| Subtotal | 8.45 × 1 | S/ 8.45 |
| Descuento | 8.45 × 10 % | S/ 0.85 |
| Base imponible | 8.45 − 0.85 | S/ 7.60 |
| IGV | 7.60 × 18 % | S/ 1.37 |
| **Total** | **7.60 + 1.37** | **S/ 8.97** |

## 6. Revisión del carrito generado por IA

| Fallo identificado | Corrección realizada | Pruebas relacionadas |
| --- | --- | --- |
| Redondeo con flotantes | Uso de `Decimal` y `money()`. | `test_totals.py` |
| Precio tomado del cliente | Precio obtenido del catálogo. | `test_api.py` |
| Stock sin considerar cantidades acumuladas | Validación de la cantidad existente más la nueva. | `test_stock.py` |
| Cantidad negativa al quitar | Eliminación de la línea cuando llega a cero o menos. | `test_lines.py` |
| Descuento acumulado | Reemplazo del cupón anterior. | `test_coupons.py` |

El precio recibido del cliente representa un fallo de seguridad que se comprueba mediante las pruebas de la API.

### Preguntas de revisión

1. **¿Todo el dinero es Decimal?** En la versión corregida los cálculos monetarios utilizan `Decimal`.
2. **¿El servidor es la única fuente del precio?** Sí, el precio se obtiene del catálogo.
3. **¿Se respetan las cantidades y existencias?** Las pruebas verifican la validación de cantidades y del stock acumulado, así como la comprobación al pagar.
4. **¿Repetir una acción produce el mismo resultado?** Aplicar repetidamente el mismo cupón no acumula descuentos. Agregar productos no es una operación idempotente.

## 7. Auditoría de carritos

```powershell
$env:SHOP_MODE = "ai"
$archivos = (Get-ChildItem .\carts\*.json).FullName
python manage.py audit_cart $archivos --catalogo-fijo
python manage.py audit_cart $archivos --replay --catalogo-fijo
python manage.py audit_cart $archivos --json --catalogo-fijo
python manage.py audit_cart $archivos --strict --catalogo-fijo
$LASTEXITCODE
```

| Carrito | Hallazgo principal |
| --- | --- |
| `01-correcto.json` | Sin hallazgos. |
| `02-precio-del-cliente.json` | `PRICE_MISMATCH` |
| `03-stock.json` | `OVER_STOCK` |
| `04-cantidad-negativa.json` | `BAD_QTY` |
| `05-cupon-doble.json` | `MULTIPLE_COUPONS` |
| `06-redondeo.json` | `TOTAL_MISMATCH` |

La auditoría detectó inconsistencias en cinco carritos; uno no presentó hallazgos. En modo `strict` se obtuvo código de salida 1 debido a los errores intencionales de los archivos JSON.

`TOTAL_MISMATCH` indica una diferencia en los totales declarados, mientras que `REPLAY_MISMATCH` señala una diferencia en los cálculos de la implementación activa al reconstruir un carrito. Los carritos 03 y 04 deben ser rechazados por incumplir las reglas de existencias y cantidades.

## 8. Compuerta de evaluación (Gate)

La compuerta combina las pruebas automatizadas y la auditoría con replay. El código 0 significa aceptar, el 1 rechazar y el 2 que no se pudo evaluar la implementación.

```powershell
python manage.py gate --modo team
$LASTEXITCODE
python manage.py gate --modo ai
$LASTEXITCODE
python manage.py gate --modo ai --json
```

**Incidencia registrada:** en el informe final, la ejecución de Gate presentó un error de codificación en Windows (`UnicodeDecodeError`), seguido de un `TypeError`. Por ello, no se pudo confirmar el veredicto completo de la compuerta, aunque las pruebas automatizadas de ambos modos finalizaron correctamente.

Como posible solución, pendiente de comprobar, se pueden establecer las variables de codificación antes de repetir los comandos:

```powershell
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
```

## 9. Registro de uso de IA

| Solicitud | Respuesta | Decisión y motivo | Evidencia |
| --- | --- | --- | --- |
| Analizar la guía del laboratorio. | Identificó los 18 pasos y requerimientos. | Se utilizó para organizar el informe. | Guía y procedimiento. |
| Revisar el código fuente. | Identificó las funcionalidades implementadas y aspectos pendientes. | Se utilizó como apoyo para organizar las pruebas. | Código fuente y pruebas. |
| Organizar las evidencias. | Propuso comandos y capturas para cada fase. | Se utilizaron los comandos y se registraron los resultados reales. | Capturas del informe final. |

Se dispone del archivo `AGENTS.md` y del historial de cambios. El informe no contiene un registro completo de propuestas rechazadas del agente con su diff y veredictos antes y después.

## 10. Conclusiones

1. Se implementó un carrito de compras respetando las reglas de precios, cantidades y existencias.
2. El uso de `Decimal` permitió realizar cálculos monetarios con precisión.
3. Las pruebas automatizadas permitieron verificar las funcionalidades de ambas implementaciones.
4. La auditoría permitió detectar inconsistencias en los carritos declarados.
5. La revisión del código generado por IA es importante para comprobar que sus propuestas respeten las reglas del proyecto.

## EVIDENCIAS
