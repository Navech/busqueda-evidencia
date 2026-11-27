# Acceso a texto completo vía Biblioteca UC (recorrido del 21-11-2026)

Uso: después de elegir los artículos, para conseguir el PDF sin pedírselo al usuario.
**Navegador: siempre el Chrome del usuario** (`mcp__claude-in-chrome__*`), con su sesión UC ya
iniciada. El navegador integrado choca con bloqueos antibots (ScienceDirect devolvió 403) y no
deja los PDF en disco. Claude **nunca escribe la contraseña UC**: si la sesión caducó, se le pide
al usuario que la inicie (Chrome puede recordarla, así queda en un clic).

## Piezas del sistema
- **Buscador:** Primo VE (Ex Libris), interfaz NDE. `https://buscador.bibliotecas.uc.cl/nde/home?vid=56PUC_INST:56PUC&lang=es`
- **Proxy:** EZproxy hospedado por OCLC. Prefijo: `https://pucdechile.idm.oclc.org/login?url=<URL>`.
  Reescribe dominios con guiones: `www.ovid.com` → `www-ovid-com.pucdechile.idm.oclc.org`.
- **Resolvedor de enlaces:** Alma uresolver (`/view/action/uresolver.do?operation=resolveService&package_service_id=…`), que ya redirige por el proxy.
- **Bases A–Z:** `https://guiastematicas.bibliotecas.uc.cl/az.php` (todas con el prefijo del proxy).
  Relevantes en salud: UpToDate, ClinicalKey, Cochrane Library, Scopus, Web of Science, ScienceDirect,
  SpringerLink, Access Medicine, Medline OVID, OVID Todos los Recursos, e-Books Ovid, ProQuest Health &
  Medical, Epistemonikos, LILACS. No aparecieron DynaMed, Embase ni BMJ Best Practice.
- Otros: Búsqueda de referencias (`/nde/citationlinker`), Revistas electrónicas (`/nde/jsearch`),
  Préstamo Interbibliotecario Integrado (PIBI) y "Buscar usando IA" (`/nde/researchAssistant`).

## API interna de Primo (desde una pestaña en buscador.bibliotecas.uc.cl, con fetch y la sesión)
```
/primaws/rest/pub/pnxs?inst=56PUC_INST&vid=56PUC_INST:56PUC&lang=es&tab=TODO&scope=TODO
  &q=any,contains,<DOI o palabras>&limit=5&offset=0&sort=rank
  &pcAvailability=true&rtaLinks=true&skipDelivery=N
```
- `pcAvailability=false` muestra solo lo que la UC tiene a texto completo; con `true` se busca en todo el
  índice (así apareció Schatzker 1979, que con `false` no salía).
- En cada `doc`:
  - `delivery.availability`: `fulltext` o `no_fulltext`.
  - `pnx.links.linktopdf` / `linktohtml`: enlace directo, en formato `$$U<url>$$E…`.
  - `pnx.addata.doi`: DOI del registro.
  - `delivery.almaOpenurl`: OpenURL del resolvedor.

## Flujo recomendado por artículo
1. Acceso abierto primero (PMC, editorial, `free_for_read` en el enlace de Primo): no necesita proxy.
2. Consultar la API de Primo por DOI (o por título si no hay DOI).
3. Si hay `linktopdf`/`linktohtml`, abrir **esa** URL con el prefijo del proxy. **Es mejor que doi.org:**
   con JBJS, doi.org llevó a www.ovid.com sin acceso y el enlace `ovidsp` del buscador fue el correcto.
4. Confirmar el acceso real en la página: "SUSCRITO"/"Subscribed" y un botón PDF. **`fulltext` en Primo no
   garantiza acceso** (JBJS 2014 decía `fulltext` pero mostró "Access Article").
5. Descargar el PDF en Chrome (queda en ~/Downloads), verificar que empiece con `%PDF` y moverlo a la
   carpeta del proyecto. Antes de bajar, mostrar al usuario la lista (título, fuente y tamaño) y pedir
   **un solo OK por lote**.
6. Si no hay acceso UC: probar PIBI (préstamo interbibliotecario) o pedirle el PDF al usuario.

## Resultados de la prueba
| Artículo | Ruta | Resultado |
|---|---|---|
| Rademakers 2007, J Orthop Trauma | Primo → Journals@Ovid | Texto completo, SUSCRITO, PDF |
| Meinberg 2018, compendio AO/OTA (J Orthop Trauma) | proxy + doi.org → www.ovid.com | Texto completo; PDF de 1,3 MB con `%PDF` |
| Wasserstein 2014, JBJS Am | proxy + enlace ovidsp | Sin suscripción ("Access Article") |
| Court-Brown 2006, Injury (Elsevier) | Primo | `no_fulltext`; en el navegador integrado ScienceDirect dio 403 (antibots) |
| Haslhofer 2023, KSSTA | Primo | Acceso abierto en Springer (`free_for_read`) |
| Schatzker 1979, Clin Orthop | Primo (`pcAvailability=true`) | Indexado, `no_fulltext` → PIBI |

## Prueba en el Chrome del usuario (21-11-2026)
- El proxy entró **sin pedir login**: la sesión EZproxy ya estaba guardada en Chrome, aunque Primo mostraba "Mi cuenta"
  sin iniciar. Para el acceso basta con la sesión del proxy, no con la de Primo.
- La extensión de Chrome oculta en sus respuestas las URL con parámetros (`[BLOCKED: Cookie/query string data]`).
  Se puede navegar a ellas igual, o reconstruir la URL de PDF desde la página (`/fulltext/` → `/pdf/` en Ovid).
- Descarga que funcionó: en la página del artículo, `fetch` de la URL del PDF, comprobar `%PDF-` y forzar la
  descarga con un `<a download="Nombre.pdf">`. Queda en `~/Downloads` con ese nombre.

## Pendiente por verificar
- Cuánto dura la sesión de EZproxy/Primo antes de pedir login de nuevo.
- Cómo responde ClinicalKey o ScienceDirect desde el Chrome del usuario.
