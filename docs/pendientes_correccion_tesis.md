# Pendientes de corrección de la tesis

Creado: 14/11/2026. Revisado sobre `Tesis_Determinantes_Geoespaciales_NBI_Estructura_3.0.docx` (hasta el Capítulo III).
Solo es una lista: el docx no se modificó. Cada punto dice dónde está el problema, qué dice hoy el texto, qué debe decir y de qué decisión viene. El detalle de cada decisión está en `estado_modelo.md` y `estado_extraccion_gee.md`.

Prioridad A: contradice el modelo que se estimó (corregir antes de redactar el Capítulo IV).
Prioridad B: falta describir algo que sí se hizo.
Prioridad C: redacción o consulta con el docente.

---

## A. Contradicen lo aprobado

### A1. Criterio para elegir k (pseudo-R² → AIC)
- Dónde: 2.3.6 (párrafo «La adaptación al caso boliviano conserva … el criterio de selección de k»); 3.1.2.1, tabla de adaptación, fila «Matriz de pesos» («elegido por pseudo-R² … Igual, con el AIC como prueba de robustez … Conservado»); 3.3.1 completo (ecuación 11 y párrafo «Se mantiene este criterio, y no el … AIC»).
- Dice hoy: k se elige maximizando el pseudo-R², como Peñafiel; el AIC es solo robustez.
- Debe decir: k = 5, elegido por el AIC mínimo del SEM estimado por máxima verosimilitud para k = 2 a 15 (Kubara y Kopczewska, 2023); k = 4 y k = 6 son equivalentes (ΔAIC < 2). El pseudo-R² se informa como comparación (máximo en k = 2). Razones: el pseudo-R² de spreg no incluye el componente espacial λWu y solo varía entre 0,604 y 0,615; k = 2 tiene ΔAIC = 19,8; y con k = 2 el SAR ajusta mejor que el SEM. Aclarar que el AIC sale del SEM por máxima verosimilitud y los coeficientes del SEM por GMM robusto (por eso la frase de que el GMM no produce verosimilitud sigue siendo cierta, pero ya no justifica quedarse con el pseudo-R²). En la tabla de adaptación, la fila pasa a «Adaptado».
- Origen: decisión del 13/11/2026 (Etapa 4).

### A2. VIIRS: máximo anual → media anual
- Dónde: 3.1.2.1, tabla de adaptación, fila «Luminosidad nocturna» («Máximo anual … Igual … Conservado»); 3.4.1, matriz operacional, fila VIIRS; 3.4.3.1 (ecuación 14 y el párrafo «El máximo anual sigue al modelo de referencia…»).
- Dice hoy: máximo de los 12 valores mensuales de 2023, en logaritmo.
- Debe decir: media de los 12 compuestos mensuales de 2023 (`viirs_media_anual`), en logaritmo natural. Reescribir la ecuación (14) como promedio. Justificación: el máximo está contaminado por incendios en las tierras bajas (Spearman con NDVI +0,29; razón máximo/media 1,53 en el tercil de NDVI bajo frente a 1,94 en el alto). El máximo queda solo como comparación con Peñafiel (prueba R6) y el VNL V2.2 enmascarado en asinh como robustez (R2; Elvidge et al., 2021). En la tabla de adaptación, la fila pasa a «Adaptado».
- Origen: decisión del 11/11/2026.

### A3. Cobertura urbana: MODIS → WorldCover (en logaritmo)
- Dónde (todas las menciones):
  - Índice: títulos de 2.2.5 y 3.4.3.4.
  - 1.1.1 (párrafo «Esta evolución de la literatura… combinar VIIRS con NDVI, MNDWI y la clasificación…»).
  - 1.2.3 (párrafo «Para responder a esta pregunta…», lista de determinantes).
  - 1.3.2, objetivo específico 2 («cobertura de suelo (MODIS)»), y su copia en 3.1.5, matriz metodológica.
  - 1.4, cuarta hipótesis específica (H1/H0 y «Variable independiente: … (MODIS)»). Ver C1.
  - 1.5.1 (párrafo «Frente a este costo… cobertura de suelo (MODIS)»).
  - 2.2.5 completo (definición, ecuación 6, resolución de 500 m, exactitud, «urban and built-up»).
  - 2.3.6, tabla de antecedentes, fila «Presente estudio» (variables: «… MODIS»), y párrafo «Segundo, se incorpora la proporción de cobertura urbana de MODIS…».
  - 3.1.2.1, tabla de adaptación, fila «Proporción urbana (MODIS)», y párrafo «Los cambios responden a tres criterios… incorporar la proporción urbana de MODIS».
  - 3.1.3.1, fuentes secundarias («NASA: producto MODIS… MCD12Q1»).
  - 3.3.2, ecuación (12) y definición de URB («según MODIS, en porcentaje»).
  - 3.4.1, matriz operacional, fila URB.
  - 3.4.3.4 completo.
- Debe decir: porcentaje del área del municipio clasificada como construida (clase 50, Built-up) en ESA WorldCover v200, 2021, 10 m (Zanaga et al., 2022), en logaritmo natural. Robustez: Dynamic World V1, 2023 (moda anual, clase 6 built; Brown et al., 2022). Justificación del cambio: con MODIS, 112 de 343 municipios tenían 0 % urbano (error de medición probable a 500 m) y el signo cambiaba según la transformación; eliminar los ceros sesgaba la muestra (NBI 60 frente a 47) y rompía la matriz de vecinos. Justificación del logaritmo: asimetría 7,98 en nivel frente a 0,17 en logaritmo; en nivel el resultado depende de unas pocas ciudades.
- Origen: decisiones del 11 y 12/11/2026.

### A4. Ecuación (12): URB en niveles
- Dónde: 3.3.2, ecuación (12) y su lista de definiciones.
- Dice hoy: β₄ URB_i, «en porcentaje».
- Debe decir: β₄ ln(URB_i), con URB de WorldCover. Revisar también el orden de los términos: en el modelo estimado el orden es ln VIIRS, NDVI, MNDWI, TO, ln URB (no cambia nada, solo para que coincida con las tablas).

### A5. Procesamiento de Sentinel-2 (NDVI y MNDWI)
- Dónde: 3.1.2.1, tabla de adaptación, fila «NDVI y MNDWI» («Igual … Conservado»); 3.4.3.2 y 3.4.3.3 («Siguiendo al modelo de referencia, se seleccionan las escenas … con menos de 20 % de nubes…»).
- Falta: además del filtro de escenas con menos de 20 % de nubes, se aplicó la máscara Cloud Score+ (`cs_cdf` ≥ 0,60) píxel a píxel antes de promediar (cambio deliberado frente a Peñafiel); escala de reducción de 10 m con `tileScale` 4. Ningún municipio quedó sin escenas; 9 municipios de los Yungas y el trópico tienen menos de 15 observaciones despejadas por píxel. En la tabla de adaptación, la fila pasa a «Adaptado». Citar Cloud Score+ (Pasquarella et al., 2023; verificar la referencia).
- Origen: decisiones del 7 y 8/11/2026.

### A6. Armonización de datos (3.4.4)
- Escala de procesamiento: dice que se simplifica la geometría y se ajusta la escala en municipios grandes. Lo que se hizo: escala de 10 m en todos, `tileScale` 4, geometrías redondeadas a 6 decimales (solo Coripata con el polígono original). Corregir.
- Valores nulos: la regla de ln(1 + VIIRS) no se activó porque `viirs_media_anual` no tiene ceros (mínimo 0,19); se usó ln directamente. WorldCover tampoco tiene ceros. Decirlo así.
- Unión de tablas: añadir que POBREZA.xlsx escribe «TIOCa» en dos TIOC (Raqaypampa y Jatun Ayllu Yura) y se corrigió a «TIOC-».

### A7. Objetivo específico 4 y «spillovers»
- Dónde: 1.3.2, objetivo específico 4, y su copia en 3.1.5; 1.2.1.2 (tercer efecto: «falta de identificación y gestión de los spillovers espaciales»).
- Problema: el SEM pone la dependencia espacial en el error (λ); no estima efectos de derrame de las variables explicativas ni del NBI vecino. Prometer «spillovers» en el objetivo deja un objetivo que el modelo no cumple.
- Propuesta: en el objetivo 4, cambiar «la existencia de dependencia y spillovers espaciales» por «la existencia de dependencia espacial de la pobreza entre municipios». En 1.2.1.2 se puede mantener como problema, pero en el Capítulo IV debe aclararse que el SEM mide dependencia en factores no observados y no derrames.

---

## B. Falta describir lo que se hizo (Capítulo III)

### B1. Análisis exploratorio espacial (Etapa 2)
No aparece en el Capítulo III. Añadir: I de Moran global del NBI con k-NN para k = 2 a 15 (9999 permutaciones) y LISA con k = 6 (entero más cercano a la media de vecinos por contigüidad tipo reina, 5,51), permutación condicional y corrección por comparaciones múltiples con FDR de Benjamini-Hochberg (q < 0,05). Referencias a verificar: Anselin (1995), Benjamini y Hochberg (1995).

### B2. Diagnósticos del MCO (Etapa 3)
3.3.2 solo menciona el VIF. Se aplicaron también: Jarque-Bera y Shapiro-Wilk (normalidad), Breusch-Pagan, Koenker-Bassett y White (heterocedasticidad), RESET (forma funcional), distancia de Cook y DFBETAS (influencia), y errores HC1. Mencionarlos en una frase cada uno.

### B3. Estimadores usados
Precisar en 3.3.2: GM_Error_Het (principal, coeficientes y pruebas), GM_Error (el de Peñafiel, comparación), ML_Error (para el AIC) y ML_Lag (para comparar el SEM con el SAR por AIC en cada k). El I de Moran final se calcula sobre los residuos filtrados del SEM.

### B4. Contraste de la hipótesis general
3.3.2 explica cómo se contrastan las específicas, pero no la general. Añadir: prueba de Wald conjunta de que los cinco coeficientes son cero, con la matriz de varianzas robusta del GMM (resultado: χ²(5) = 474,2; p < 0,0001). Opcional: decir que para H1 de signo negativo se informa también la prueba unilateral (no cambia ninguna decisión del modelo principal).

### B5. Batería de robustez (Etapa 5)
3.3.2 solo anuncia el modelo con asalarización. Se hicieron 12 pruebas, todas con GM_Error_Het y k = 5, cambiando una cosa por vez: Dynamic World en lugar de WorldCover; VIIRS enmascarado en asinh con escalas ×1, ×10, ×100 y ×1000; matriz reina con Coipasa unida a su vecino más cercano y con Coipasa como isla; sin Uru Chipaya; ln VIIRS con su cuadrado; VIIRS máximo anual (comparación con Peñafiel); control de altitud media municipal y de % del área sobre 3000 m (SRTM GL1 v3, 30 m; referencia a verificar: Farr et al., 2007). Explicar la isla de Coipasa en la matriz reina.

### B6. Modelo con tasa de asalarización (3.3.2 y 3.4.3.6)
Datos ya extraídos (14/11/2026); el texto de 3.3.2, 3.4.1 (fila ASAL) y 3.4.3.6 se mantiene. Añadir en 3.4.3.6: (a) según la nota (2) del INE, la categoría «empleada(o) u obrera(o)» incluye a las trabajadoras y los trabajadores del hogar, así que la definición ya los cuenta como asalariados; (b) la variable se toma del bloque 2024 del Cuadro 4, fila total del municipio (ambos sexos, área total); (c) se probó también la cota inferior, con todos los ocupados en el denominador.

---

## C. Redacción del Capítulo IV y consultas con el docente

- C1. Cuarta hipótesis (cobertura urbana): la nueva redacción con WorldCover está pendiente de aprobación del docente. El resultado no cambia: se rechaza H0 (β −6,61; z −9,48).
- C2. Hipótesis de la Tasa de Ocupación: no se rechaza H0 y el signo es contrario y significativo (β +1,40; z +8,63; igual en 14/14 valores de k y 12/12 pruebas). Decisión ya tomada: se mantiene H0 y se explica, sin reformular la hipótesis. No presentarlo como «la TO es rural»: la TO casi no se relaciona con la cobertura construida (r = −0,08). Evidencia para la discusión (Etapa 7): la TO correlaciona +0,78 con el % de ocupados por cuenta propia y −0,79 con la asalarización; con la asalarización en lugar de la TO, el coeficiente es −1,10 (z −11,4): la calidad del empleo sí se asocia con menor NBI. Es asociación, no efecto causal.
- C2b. Modelo con asalarización: al entrar la ASAL, el NDVI baja a la mitad (−13,1; z −2,05) y deja de ser significativo con k = 2 a 4, y el VIIRS pasa a signo positivo (p 0,07). Decirlo al discutir la robustez de NDVI y VIIRS.
- C2c. Limitación de los datos: el % de ocupados sin categoría ocupacional (media 10,6 %, hasta 22,8 %) correlaciona +0,72 con el NBI. La conclusión no cambia con la cota inferior de la tasa, pero conviene mencionarlo.
- C3. Hipótesis de VIIRS: no se rechaza H0, pero la urbanización conjunta (VIIRS + construido) es significativa (χ²(2) = 171,7); ambas variables miden casi lo mismo (r = 0,76). Lo que no se sostiene es atribuir el efecto a la luz por separado.
- C4. Hipótesis del MNDWI: se rechaza H0 en el límite (p = 0,045) y deja de ser significativa con Dynamic World y con las dos matrices reina. Presentarla como evidencia débil. Mencionar la costra salina de los salares (Uru Chipaya, Tahua, Esmeralda, etc.), que el índice confunde con agua.
- C5. NDVI: se rechaza H0 en todas las pruebas, incluido el control por altitud, pero NDVI y altitud correlacionan −0,89: no se puede descartar del todo que capte región ecológica y no vegetación.

---

## D. Referencias nuevas por agregar o verificar
Verificar cada una (autores, año, DOI) antes de citarla:
- Zanaga et al. (2022), ESA WorldCover 10 m 2021 v200.
- Brown et al. (2022), Dynamic World.
- Pasquarella et al. (2023), Cloud Score+.
- Elvidge et al. (2021), VNL V2 (revisar si las menciones actuales de Elvidge son esta obra).
- Anselin (1995), LISA.
- Benjamini y Hochberg (1995), FDR.
- Farr et al. (2007), SRTM.
- Pruebas de diagnóstico del MCO (Breusch y Pagan; Koenker; White; Jarque y Bera; Ramsey), si se citan en B2.
Ya están en la bibliografía: Arraiz et al. (2010), Kelejian y Prucha (1999), Kubara y Kopczewska (2023), Anselin et al. (1996).
