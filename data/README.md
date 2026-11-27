# data/

Esta carpeta **no contiene correos**. Los datos crudos no se suben al repositorio (ver `.gitignore`);
se descargan con un script y se anonimizan antes de usarse.

## Estado

- **Hito 1 (finalizado — propuesta):** fuentes y condiciones de uso declaradas en la propuesta (`docs/phishguard_agent_hito1.pdf`), definición de métricas/umbrales (M1–M7) y evaluación inicial del agente sobre el simulador (`src/phishguard/simulator.py`).
- **Hito 2 (finalizado — pipeline ejecutado con datos reales):** `download_data.py` (descarga con confirmación de términos, hash SHA-256 y manifiesto en `experiments/hito2/download_manifest.json`), `anonymize.py` (direcciones y nombres de encabezado con hash HMAC, teléfonos enmascarados, encabezados que delatan fuente o época eliminados), `make_splits.py` (deduplicación y partición 70/15/15 estratificada por clase y fuente, semilla 42) y `baseline.py` (líneas base B0 y B1 en validación y prueba dejando una fuente fuera, LOSO). Probado con corpus **sintéticos** (`python -m unittest discover -s tests -v`) y ejecutado con corpus **reales** (**18 564** correos netos en `experiments/hito2/anonymization_report.json` y `experiments/hito2/resumen_conteo_por_fuente_clase.csv`), con informe documentado en `docs/hito2_informe.md` y `docs/Phisguard_hito2.pdf`.
- **Hito 3 (en curso):** realizar el informe IEEE final por los integrantes (comparación de modelos, resultados finales, análisis de errores y limitaciones), completar el repositorio y actualizar la bitácora de uso de IA (`docs/bitacora_ia.md`).

## Cómo se ejecuta (en un equipo con acceso a internet)

```bash
python download_data.py --list                        # revisar qué archivos publica cada sitio
python download_data.py --source all --accept-terms spamassassin,enron,nazario   # SOLO tras leer los términos
# Nigerian Fraud: copiar los archivos a data/raw/nigerian/ a mano (no hay descarga automática)
python anonymize.py                                   # data/raw/ -> data/processed/emails.jsonl.gz
python make_splits.py                                 # deduplica, particiona y escribe experiments/hito2/*.csv
                                                      # (--near-dedup además deja un correo por plantilla)
python baseline.py                                    # B0 y B1 en validación; luego --loso; --final una sola vez
```

El archivo de Enron pesa ≈ 1,7 GB: descargarlo con buena conexión. Para limitar Nazario a ciertos años: `--include "phishing-202[0-5]"`.
`data/raw/` y `data/processed/` están en `.gitignore`. Lo que sí se sube son los conteos de `experiments/hito2/`.
`--accept-terms` existe a propósito: el script se niega a descargar una fuente hasta que alguien confirme haber leído
sus condiciones. De Nazario se excluyen los archivos `private-*` (un tercero advierte posibles restricciones).

## Limitaciones del preprocesamiento (declarar en el informe)

- Los **nombres** se anonimizan solo en encabezados; en el cuerpo no se detectan (no hay NER). Direcciones de correo y
  teléfonos sí se enmascaran por expresiones regulares, que pueden dejar casos sueltos o dar falsos positivos.
- Los marcadores de fuente (`SOURCE_MARKERS`) se borran, o se cambian por un dominio neutro rotativo, pero la lista no es
  exhaustiva. Tras construir el conjunto hay que revisar `experiments/hito2/shortcut_tokens.csv` y ampliarla.
- Se eliminan fechas y encabezados técnicos, pero el **estilo de época** sigue en el texto (2000–2003 frente a
  2020–2025): se mide con la prueba de dejar una fuente fuera y con el análisis por subgrupo.
- El idioma se estima con una heurística de palabras vacías, no con un detector entrenado.
- El texto anonimizado de `data/processed/` sigue siendo correo real: no se comparte ni se sube al repositorio.

## Fuentes previstas y condiciones de uso

Consulta inicial hecha el 2026-11-11 mediante búsqueda asistida por IA y confirmada por **Rubén Enrique González Caro** (2026-11-16 en `docs/verificacion_fuentes.md` para SpamAssassin y Enron; `experiments/hito2/download_manifest.json` registra la aceptación de términos de descarga el 2026-11-17), ampliada y completada el **2026-11-26** por **Camilo Villadiego Iriarte** para **Nazario** y **Nigerian Fraud** (ver `docs/bitacora_ia.md`).
SpamAssassin y Enron no declaran licencia formal (solo avisos del autor); Nazario publica `LICENSE.txt` (documentado como CC BY 4.0) y Nigerian Fraud proviene de la colección CLAIR bajo CC BY-SA 3.0 US (con espejos bajo CC BY-SA 4.0 / MIT).

| Fuente | Rol | Condiciones de uso (resumen, en nuestras palabras) | Estado |
|---|---|---|---|
| Nazario Phishing Corpus (monkey.org/~jose/phishing) | Phishing | El índice oficial (`https://monkey.org/~jose/phishing/`) publica `LICENSE.txt` (~18 KB) y `README.txt` (~961 B). Según la documentación del repositorio y distribuciones académicas asociadas, se distribuye bajo **CC BY 4.0** (Creative Commons Attribution 4.0 International): permite copiar, adaptar y usar en investigación/ML con atribución obligatoria a **Jose Nazario**, indicando la licencia y los cambios realizados. El copyright de los textos individuales permanece con los remitentes originales; al ser correos reales con URLs potencialmente activas y posibles PII, requiere manejo aislado y sanitización. El archivo `private-phishing4.mbox` podría tener restricciones, por lo que `download_data.py` y `anonymize.py` excluyen `private*`. *(Nota: la búsqueda web confirmó la existencia de `LICENSE.txt` y `README.txt` en el índice oficial y la licencia CC BY 4.0 asociada, sin exponer el texto literal íntegro de ambos `.txt`.)* | Verificado vía búsqueda web el 2026-11-26: confirmados en el índice oficial `README.txt`, `LICENSE.txt`, `phishing0.mbox`–`phishing3.mbox` (2005–2007), `20051114.mbox`, `private-phishing4.mbox` y los archivos anuales `phishing-2015` a `phishing-2025`. En `experiments/hito2/download_manifest.json` ya constan descargados `phishing-2015` a `phishing-2025` y `phishing0.mbox`–`phishing3.mbox` (`terms_accepted: true`, 2026-11-17), aunque en `experiments/hito2/anonymization_report.json` de la corrida registrada no aparece procesada la fuente `nazario` |
| SpamAssassin public corpus (spamassassin.apache.org/old/publiccorpus/readme.html) | Legítimo (ham: `easy_ham`, `hard_ham`) | El README del corpus dice que los mensajes salieron de foros públicos, fueron enviados a su mantenedor sabiendo que podían publicarse, los envió él mismo o son boletines de sitios públicos. Pide **no enviar estos correos a un sistema de correo activo** y avisar si se publica un trabajo que los use. Los encabezados tienen ofuscación parcial de direcciones. No declara licencia. | Leído en el README; el índice de archivos se verificó el 2026-11-12 (`20030228_easy_ham`, `20030228_easy_ham_2`, `20030228_hard_ham`). Confirmar abriendo el enlace |
| Enron, Carnegie Mellon (cs.cmu.edu/~enron) | Legítimo, correo corporativo | El responsable (W. W. Cohen) lo distribuye como recurso para investigación sobre herramientas de correo y pide **sensibilidad con la privacidad** de las personas, muchas ajenas a la investigación. Versión vigente: 7-may-2015, sin adjuntos y con algunos mensajes eliminados por solicitud de empleados. No declara licencia. | Releído el 2026-11-12; el archivo es `enron_mail_20150507.tar.gz` (≈ 1,7 GB según la página). Confirmar abriendo el enlace |
| Nigerian Fraud (CLAIR / Radev 2008; compilado en arXiv:2405.11619 y arXiv:2507.17978) | Phishing (fraude de pago anticipado), segunda fuente de phishing | Fuente original: **CLAIR collection of fraud email** (Dragomir R. Radev, 2008, *ACL Data and Code Repository*, `ADCR2008T001`, `http://aclweb.org/aclwiki/CLAIR_collection_of_fraud_email`), licenciada bajo **CC BY-SA 3.0 US** (`© 2008 Dragomir Radev`), que permite compartir y adaptar el corpus manteniendo la misma licencia (ShareAlike) y exige citar a Radev (2008). Distribuciones derivadas: en Kaggle (*Fraudulent E-mail Corpus*) bajo **CC BY-SA 4.0**; la compilación en Kaggle asociada a `arXiv:2405.11619` (`Nigerian_Fraud.csv`, Al-Subaiey et al., 2024) bajo **MIT** / **CC BY-SA 4.0**; y *MeAJOR Corpus* (`arXiv:2507.17978`, Mendes et al., 2025) bajo **CC BY 4.0**. En todos los casos exige atribución a los autores (y ShareAlike si se parte de la distribución ACL o Kaggle CC BY-SA). | Verificado vía búsqueda web el 2026-11-26 (fuente original ACL `ADCR2008T001` y espejos derivados). Ya procesado en la corrida real del Hito 2 (`experiments/hito2/anonymization_report.json`: 6 973 correos leídos y 6 553 conservados tras deduplicación en `resumen_conteo_por_fuente_clase.csv`). Al colocarse manualmente en `data/raw/nigerian/`, no figura en `download_manifest.json`; registrar la URL exacta del espejo descargado |

### Consecuencias para el diseño (discutido por el equipo)

- El `.gitignore` y el plan de no subir correos crudos son coherentes con las tres condiciones.
- Anonimizar direcciones, nombres y teléfonos (`anonymize.py`) es necesario por la petición de privacidad de Enron.
- La propuesta del Hito 1 **no excluye a Nazario**, sino que añade **Nigerian Fraud** como segunda fuente de phishing para que la prueba «dejando una fuente fuera» (M5 / LOSO) sea calculable (si solo hubiera una fuente de phishing, apartarla durante la evaluación dejaría el entrenamiento sin clase positiva). Ambas fuentes están confirmadas en la tabla superior; no obstante, en la corrida registrada en `experiments/hito2/anonymization_report.json` solo aparece procesada `nigerian` (por lo que en `experiments/hito2/loso_plan.csv` excluir `nigerian` figura como no calculable), quedando pendiente incluir también `nazario` —ya listada en `experiments/hito2/download_manifest.json`— para completar M5 sobre la clase positiva.
- Del corpus SpamAssassin solo se usaría el *ham*; su *spam* no es phishing y no debe entrar en la clase positiva.
- Nunca ejecutar el agente conectado a un buzón real con estos correos (aviso de SpamAssassin).

Subconjunto en español: por buscar. Si no existe, se declara como limitación.
