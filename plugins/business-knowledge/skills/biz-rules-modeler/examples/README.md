# Ejemplo de biz-rules-modeler

Entrada: Glosario TRM con gate G3 aprobado, BCP/BO/BCAP con sus gates aprobados y fuentes funcionales autorizadas (visión, procesos, políticas, User Stories, decisiones registradas).
Salida esperada: BR; `business/rules/BR-NNN.md` (uno por regla) más `business/rules/CTLG-BR.md` (CTLG); matriz de trazabilidad de reglas como sección de cada BR.
Bloqueo de ejemplo: afirmación sin fuente => registrar pregunta abierta con responsable y marcar CONDITIONAL o NOT_READY; no inventar contenido.

Ejemplo de entrada (`reglas.json`, una regla):

```json
[{
  "title": "Descuento máximo por cliente",
  "description": "Ningún pedido supera el 15 % de descuento sin aprobación.",
  "statement": "El descuento total de un pedido no puede superar el 15 % del precio de lista.",
  "owner": "team:comercial",
  "rule_type": "restriccion",
  "origin": "Política de descuentos del comercio (src-001)",
  "evidence_level": "fact",
  "conditions": "Aplica a pedidos B2B; no a muestras gratuitas.",
  "states": "Un pedido aprobado no admite cambios de descuento.",
  "examples": [{"kind": "valido", "case": "Pedido B2B con 10 % de descuento."},
               {"kind": "invalido", "case": "Pedido B2B con 20 % de descuento sin aprobación."}],
  "terms": ["TRM-001"],
  "sources": [{"id": "src-001", "resource": "docs/politica-descuentos.md", "title": "Política de descuentos"}]
}]
```
