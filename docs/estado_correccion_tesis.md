# Estado de las correcciones de los capítulos I a III y de la redacción del Capítulo IV

Actualizado: 16/11/2026. Versión vigente: `Tesis_Determinantes_Geoespaciales_NBI_Estructura_3.8.docx` (v3.7 + apartados 4.1 y 4.2 redactados; capítulos I a III sin cambios respecto de la v3.7). Complementa a `pendientes_correccion_tesis.md`, cuyos puntos A y B ya están aplicados.

## Aplicado en v3.5 a v3.7
- A1 a A7 y B1 a B6, más la hipótesis 4 con WorldCover, aprobada por el docente el 15/11/2026.
- 2.2.5 reescrito con WorldCover (aprobado por el docente).
- Menciones de MODIS que la nota no listaba: 1.1 (como ejemplo de la literatura: «MODIS o ESA WorldCover»), 1.6.1, el antecedente de Turriago-Hoyos (2.3) y el VIIRS en 2.2.2 (la advertencia de MODIS ahora remite al apartado 2.2.5).
- 1.1 y 1.5.1: VIIRS registra a diario y se distribuye en compuestos mensuales; Sentinel-2 revisita cada pocos días; WorldCover se publica en versiones puntuales (se usa la de 2021).
- 3.1.2.1: se conserva el tipo de matriz (k-NN), no el procedimiento de selección de k.
- 3.1.3.1: capa de límites «en su versión detallada» (antes decía GeoJSON).
- 3.3.2 (v3.7): el I de Moran de los residuos del MCO y las pruebas LM se calculan para k = 2 a 15 y se reportan con la matriz del modelo final (k = 5); el texto aclara que k se elige después, con el SEM ya estimado, y que se verifica que la decisión sea la misma en todo el rango. La Tabla 2 y el párrafo de los cuatro criterios dicen lo mismo. El LISA sigue con k = 6.
- Correlación de Spearman entre el VIIRS máximo anual por píxel (`viirs_avg_rad_max`) y el NDVI: 0,2917; se usa +0,29. Con el máximo de los promedios mensuales del municipio da 0,169. Las cifras 1,53 y 1,94 son las medianas de la razón máximo/media por tercil de NDVI (las medias son 1,605 y 2,195).
- El amarillo se mantiene en todo lo relacionado con la asalarización (19 párrafos o celdas).

## Capítulo IV (v3.8, 16/11/2026)
Decisiones del usuario antes de redactar:
- Cuando una cifra de `estado_modelo.md` no coincide con la tabla de Drive, vale la tabla. Casos: LISA, significativos con k = 6 que se mantienen de k = 5 a 15 = 81 % a 95 % (T9; la nota decía 83 %); valor p del MNDWI en el SEM desde k = 5 = 0,017 a 0,047 (T20; la nota decía 0,034); prueba conjunta VIIRS + construido en 13 especificaciones, principal + 12 (T24; la nota decía 11); z del NDVI en la robustez de −4,11 a −2,37 (T25); mayores DFBETAS positivos de VIIRS: Cochabamba, Oruro, El Alto, San Pedro (Pando), Colcapirhua (T15).
- Títulos: se mantienen los de la v3.7 («CAPÍTULO IV: RESULTADOS Y ANÁLISIS», «4.2. Comprobación de hipótesis», «4.3. Implicaciones de política pública»), no los de `Formato_Tesis.docx`.
- La prueba SLX se menciona en 4.1.3.4 (15,59; p = 0,008 con k = 5; significativa en los 14 k) y se retoma como limitación en 4.2.8. No se estimó ese modelo.
- Las hipótesis se nombran «primera» a «quinta hipótesis específica» (el 1.4 no las numera); las figuras de Drive dicen HE1 a HE5 y la nota de la figura lo aclara.

Estructura redactada:
- 4.1.1 descriptivo (4.1.1.1 NBI, 4.1.1.2 explicativas, 4.1.1.3 correlaciones); 4.1.2 autocorrelación (Moran global, LISA); 4.1.3 MCO (resultados, diagnósticos, influencia y sensibilidad de VIIRS, LM); 4.1.4 selección de k; 4.1.5 SEM (resultados con ecuación 16, residuos filtrados, estabilidad según k, magnitudes); 4.1.6 robustez; 4.1.7 modelo con asalarización (todo en amarillo).
- 4.2.1 regla y resumen; 4.2.2 a 4.2.6 una hipótesis por apartado; 4.2.7 hipótesis general y dependencia espacial; 4.2.8 síntesis y limitaciones. Los párrafos sobre asalarización dentro de 4.2 van en amarillo.
- Tablas 5 a 22 y Figuras 8 a 32 (25 figuras de Drive). Origen de las tablas: T1 (A y B), T2, T4, T3a, T6, T10 (+ totales de T7), T11 + T12 + T13, T14, T16, fila k = 5 de T18, T19 resumida, T21 + T22 + T31, T29, T25, T35b (filas laborales), T33 + T34, T28, T30. La Tabla 6 no lleva la columna de mediana.
- Formato: el del Capítulo III (título con SEQ, tabla Arial 10 con bordes, «Nota. Elaboración propia…»; ecuación centrada con número a la derecha y bloque «donde:»).

Segunda y tercera pasada (16/11/2026, tras la revisión del chat del modelo):
- Figura 22 (residuos del MCO): reemplazada por el `fig14_mapa_residuos_mco.png` regenerado con k = 5 (leyenda con I de Moran = 0,324); se quitó la aclaración de la nota.
- 4.1.6: el VIF del NDVI «sube de 1,20 a 5,72» con la altitud media (6,66 la altitud); con el % del área sobre 3000 m es 4,59 (hoja C2 de `cifras_complementarias.xlsx`).
- 4.1.3.3: se aclara que, de los cinco municipios con mayores DFBETAS positivos de VIIRS, cuatro son ciudades y San Pedro (Pando) no es urbano y tiene el NBI más alto.
- 4.1.2.2: «61 de los 75 conservan su categoría en al menos 10 de los 14 valores de k (27 de los 35 Alto-Alto, 33 de los 37 Bajo-Bajo y 1 de los 3 Alto-Bajo)», con la aclaración de que el conteo incluye k = 6 y que, como k = 2 no detecta conglomerados con FDR, el máximo posible es 13 de 14 (hoja C1).
- Todas las cifras del capítulo que no salen de T1 a T36 están cotejadas contra la hoja C1 de `cifras_complementarias.xlsx` y coinciden.

## Pendiente
- Revisión del Capítulo IV por el usuario, en especial las explicaciones marcadas como plausibles (VIIRS frente a Peñafiel, NDVI y contraste ecológico, TO alta «por necesidad»).
- Anexos: el texto remite a ellos para T1 (C y D), T3b, T5, T5b, T8, T9, T14b, T15, T15b, T18 completa, T19 completa, T20, T23, T24, T26, T27, T32, T35, T36 y las figuras fig2, fig3a–f, fig4a–e, fig8, fig9, fig10, fig15, fig17a–e, fig18, fig19 (k = 2) y fig20. Falta armarlos.
- 4.3 Implicaciones de política pública, conclusiones y recomendaciones.
- Actualizar en Word el índice, la lista de tablas y la de figuras.
- Ordenar alfabéticamente la bibliografía en una sola lista (las 14 referencias nuevas están después de la de Peñafiel). El Capítulo IV no añade referencias nuevas.
