# Estado de las correcciones de los capítulos I a III y de la redacción del Capítulo IV

Actualizado: 18/11/2026. Versión vigente: `Tesis_Determinantes_Geoespaciales_NBI_Estructura_4.4.docx` (v3.7 + Capítulo IV completo, conclusiones y recomendaciones, bibliografía ordenada y anexos A a K; capítulos I a III con las correcciones puntuales listadas en v3.9, v4.1, v4.2, v4.3 y v4.4). Complementa a `pendientes_correccion_tesis.md`, cuyos puntos A y B ya están aplicados.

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

## Anexos (v3.8 con anexos, 16/11/2026)
Decisiones del usuario: el anexo de código lleva la lista de scripts explicados y el enlace del repositorio (sin el código completo); la tabla LISA de los 343 municipios se incluye entera.
- Diez anexos (A a J), con tablas y figuras rotuladas por anexo («Tabla B1», «Figura E3») como texto con estilo de título de tabla; no usan campos SEQ, así que no entran en las listas automáticas de tablas y figuras. Cada anexo empieza en página nueva con estilo Título 2. Tablas en Arial 9 (la de 343 municipios en Arial 8).
- A. Código y datos: enlace a https://github.com/fabricioloaiza/determinanates-nbi-bolivia y Tabla A1 con los scripts de extracción, preparación, modelo (00 a 09) y pruebas.
- B. Descriptivo: T1 (bloques C y D), T3b, T5, T5b; fig2 (panel), fig3a–f, fig4a–e.
- C. LISA: T9; fig8.
- D. MCO: T14b, T15b, los 22 municipios de T15 con distancia de Cook > 4/n (no los 343), T18 completa en dos tablas; fig9, fig10.
- E. SEM: T19 completa en dos tablas, T20 en formato ancho (coeficiente y EE por k), T23; fig15, fig17a–e, fig18, fig19 (k = 2).
- F. Robustez: T24 en dos tablas (ajuste; coeficientes con EE), T26 con T27 en la nota; fig20 (panel).
- G. Hipótesis: T32 (coeficiente y z por k; la decisión es la misma en los 14 k y va en la nota).
- H. Asalarización (en amarillo): T35, T36.
- I. Cifras complementarias: C1 completa sin la columna de cotejo (las filas de la etapa 7, en amarillo) y C2.
- J. T8 completa (343 municipios).
- Las tablas de los anexos se generan desde los xlsx de Drive sin recalcular nada. Se comprobó que las hojas modificadas el 16/11 (etapas 1, 3 y 4) siguen coincidiendo con las cifras del Capítulo IV.
- No se incluyeron C3 a C6 ni los resultados de `09_supuestos_distribucion.py` (S1 y S2), que el Capítulo IV no cita.

## v3.9 (17/11/2026): supuestos de distribución y apartado 4.3
- La numeración de hipótesis del 1.4 ya estaba corregida; no hay nada que rehacer (aclarado por el usuario).
- 4.2.8: novena limitación (residuos filtrados no normales, Jarque-Bera 11,47, p 0,003; con logit del NBI no cambian signos ni decisiones) y Anexo K (S1 y S2 de `supuestos_distribucion.xlsx`).
- 4.3 redactado en tres partes: 4.3.1 marco vigente (coparticipación por población, Ley 031 y Ley 1492; fórmula de población recalculada por NBI de la Ley 2235; Mapa de NBI 2024 de INE y UDAPE; PGDES 2026-2035 y PDES 2026-2030 sin tratar en la ALP a fines de octubre de 2026; agenda 50/50 y ley especial de coparticipación en elaboración); 4.3.2 experiencias comparables (modelo de equidad territorial del COOTAD de Ecuador, Guevara-Rosero et al., Peñafiel, Togo en Aiken et al. 2022); 4.3.3 cinco lineamientos (componente de carencias en la distribución; planificación por conglomerados; provisión de servicios según concentración; no usar la TO como indicador y, en amarillo, seguir la asalarización; ensayo de indicador satelital entre censos) y lo que los resultados no sostienen.
- Tablas 23 (instrumentos) y 24 (síntesis hallazgo-lineamiento-límite). Once referencias nuevas añadidas al final de la bibliografía.
- Única afirmación que no sale de las tablas ni de C1: que municipios Alto-Alto de departamentos distintos son colindantes (comprobado con T8 y `vecinos_reina.csv`: Cochabamba-Potosí y La Paz-Oruro).
- Mapa de NBI 2024: verificado por fragmentos del PDF y la web de UDAPE (©INE, diciembre de 2025; Depósito Legal 4-1-2-2026 P.O.; edición digital; INE y UDAPE). No se confirmó que desagregue por municipio, así que el 4.3.1 atribuye el NBI municipal a INE (s.f.) y cita el Mapa solo como publicación. El Atlas «NBI 2012-2024» de UDAPE (10/12/2025, https://www.udape.gob.bo/archivos/289994) sí presenta el NBI por municipio; no se cita. Siguen sin verificar los datos de publicación del COOTAD y de la Constitución del Ecuador (Registro Oficial), puestos de memoria.
- Capítulo I matizado (17/11/2026, pedido del usuario): en 1.2.1.2 el tercer efecto pasa de «falta de identificación y gestión de los spillovers» a «desconocimiento de la estructura espacial de la pobreza», y aclara que medir si una intervención beneficia o perjudica a los vecinos requiere modelos con rezago espacial; en 1.5.2 se quitó «efectos de contagio o de arrastre» y «política social anclada en promedios departamentales o nacionales», y se reemplazó por: Bolivia usó el NBI municipal (Ley 2235) y la coparticipación se reparte por habitantes (Ley 031); ninguno considera a los municipios vecinos. Son los únicos cambios en los capítulos I a III.

## v4.0 (17/11/2026): conclusiones, recomendaciones y bibliografía
- Conclusiones: una por objetivo específico (el cuarto en dos párrafos, más uno en amarillo sobre la asalarización) y una de cierre sobre el objetivo y la hipótesis generales. Recomendaciones: a quienes elaboran la ley de coparticipación y los planes; sobre indicadores de empleo (la parte de asalarización, en amarillo); al INE y la UDAPE; cinco extensiones de investigación (rezago espacial, panel 2012-2024, componentes del NBI, no linealidad y regímenes por región, simulación fiscal); y a quienes repliquen el enfoque. El título «CONCLUSIONES Y RECOMENDACIONES» empieza en página nueva, con subtítulos «Conclusiones» y «Recomendaciones».
- Bibliografía: 94 referencias en una sola lista alfabética según APA 7 (letra por letra; un autor antes que varios con el mismo primer autor; s.f. antes que los años; leyes bolivianas bajo «Ley», por número), todas con sangría francesa. Se añadieron dos que el Capítulo I citaba sin referencia: Arias y Robles (2007, pp. 67-89 verificadas) y Elbers, Lanjouw y Lanjouw (2003). Comprobado: todas las referencias están citadas en el texto.
- 4.2.7: la frase final ya no remite a «falta de gestión de los spillovers» del 1.2.1.2 (texto que cambió); ahora dice que medir derrames requiere modelos con rezago espacial.

## v4.1 (17/11/2026): correcciones del usuario y revisión completa
- Pedidas por el usuario: 2.3.5 «cobertura construida (ESA WorldCover)» en lugar de MODIS; 2.2.2 «el producto MODIS de cobertura de suelo, de 500 m de resolución (apartado 2.2.5)» (sin repetir «motivó medir... 10 m», que ya cierra la frase); «ecuación (8)», «ecuación (9)», «el modelo SEM, ecuación (10)»; Ojeda Copa (2026) pasa a Lab TecnoSocial (2026), Unidades territoriales del nivel municipal de Bolivia 2024 (CPV-2024) [Conjunto de datos], https://lab-tecnosocial.github.io/municipios-bolivia-2024/, en 3.1.3.1, 3.2.2, la nota de la Tabla 7 y la bibliografía.
- Encontradas en la revisión y corregidas: 3.4.3.4 asimetría de WorldCover 7,98 → 8,02 (T1; 7,98 era la asimetría sin corrección muestral); 3.1.4.1 «cobertura urbana» → «construida»; 3.1.4.2 «adjuntando el código en los anexos» → «publicando el código en un repositorio de acceso abierto (Anexo A)»; tildes en títulos 2.2.1, 2.2.3, 2.2.4, 2.2.6 y en «Árbol de problemas», «Elaboración propia», «VOSviewer», «Fuente: Scopus»; «2.3. Marco teórico específico»; «(OLS)» → «(MCO)» en 1.6.1; «SARE» → «SARAR» en 1.5.3; espacio antes de % en los capítulos I a III (27 casos), como en el IV; las remisiones del Capítulo IV a «los anexos» ahora nombran el anexo y la tabla.
- Encontradas y no corregidas en v4.1 (resueltas en v4.2): Capítulo I y antecedentes satelitales; Oviedo y Arrieta-Prieto en México; títulos; resumen, abstract y palabras clave. Siguen con marcadores la portada («[Mes] de 2026») y el tribunal.

## v4.2 (17/11/2026): Capítulo I, títulos, resumen y abstract
- Capítulo I reformulado (pedido del usuario): en la región hay dos vías que corren por separado —econometría espacial de la pobreza (Turriago-Hoyos, Colombia; De Jesús Almonte, México; Guevara-Rosero, Ecuador, sin variables satelitales) y estimación de la pobreza con imágenes satelitales (Oviedo y Arrieta-Prieto, Bogotá; Newhouse et al., México, sin econometría espacial)— y solo Peñafiel (2026) combina ambas. Aplicado en la Introducción (2.º párrafo), 1.1.2 (frase de entrada de «Estudios en Colombia, Ecuador y México»), 1.2.1 (2.º párrafo), 1.2.1.1 (tercera causa) y 1.2.1.2 (cuarto efecto, con Oviedo y Arrieta-Prieto en Colombia y Newhouse et al. en México).
- Títulos según el Formato UCB y APA 7: «CONCLUSIONES» y «RECOMENDACIONES» como títulos de nivel 1 separados, cada uno en página nueva; «BIBLIOGRAFÍA» pasa a «REFERENCIAS», también en página nueva. El índice general tiene «CONCLUSIONES» y «REFERENCIAS»; «RECOMENDACIONES» aparecerá al actualizarlo en Word.
- Resumen (244 palabras, límite APA 250) y abstract redactados; la frase sobre la asalarización va en amarillo en ambos. Palabras clave: Necesidades Básicas Insatisfechas, pobreza municipal, econometría espacial, modelo de error espacial, teledetección, cobertura construida, luminosidad nocturna, Bolivia (y su versión en inglés).

## v4.3 (18/11/2026): revisión tipo tribunal (grupos 1 y 2) y dos cálculos nuevos
- Cálculos: (1) AIC del SEM corregido en `04_modelo_sem.py` y `07_robustez_asalarizacion.py`: spreg 1.9.2 cuenta ρ en ML_Lag pero no λ en ML_Error; ahora AIC = 2(k+1) − 2 lnL. Todos los AIC del SEM suben 2,00 (k = 5: 2647,67; ASAL 2562,65; cota inferior 2549,14); ΔAIC y la elección de k = 5 no cambian; SEM − SAR: k = 2 el SAR es mejor por 4,19; desde k = 3 el SEM es mejor por 5,71 a 27,50. Fig16 regenerada. (2) Nuevo `10_modelo_solo_satelital.py` (etapa10_tablas.xlsx): sin TO, pseudo-R² 0,400, R² MCO 0,446, AIC 2722,13, RMSE de Xβ 15,8 (DE del NBI 20,4); ln VIIRS pasa a −4,90 (z −2,67); solo TO: pseudo-R² 0,392. Ambos xlsx subidos al Drive de la tesis (etapa4_tablas_AIC_corregido.xlsx en Etapa 4; etapa10 en la raíz). Los cambios del repositorio no se subieron a GitHub (falta push del usuario).
- Capítulo I: tercera causa del 1.2.1.1 reformulada (los trabajos bolivianos con datos satelitales predicen, no explican: Bolivar 2023; Bolivar y Mendez 2024; Garbasevschi et al. 2026; Mendez 2026, BCDE 2026, UPB, 11/11/2026); cuarto efecto ajustado; 1.5.1 sin «costo marginal cercano a cero»: identificar las variables es un paso previo para evaluar un instrumento de seguimiento que esta tesis no construye.
- Capítulo II: 2.2.3/2.2.4 reflectancia TOA (no «de superficie»); 2.2.5 párrafo nuevo con el fundamento económico de la cobertura construida (Carruthers y Ulfarsson 2003; Hortas-Rico y Solé-Ollé 2010; Ladd 1992); 2.2.6 aclara que la definición del INE es más amplia que el estándar de 2013; 2.3.1 párrafo nuevo con los antecedentes bolivianos de predicción. Kubara y Kopczewska pasa a 2024 en citas y referencia.
- Capítulo III: 3.4.3.2 aclara que S2_HARMONIZED es nivel 1C (TOA); ecuación (11): p incluye λ.
- Capítulo IV: 4.1.4 cifras de AIC corregidas y nota sobre spreg; 4.1.5 λ del GMM homocedástico 0,555 frente a 0,612; 4.2.2 Jean et al. (2016) y conciliación con Weidmann y Schutte, y VIIRS sin la TO; 4.2.5 remite al 2.2.5; 4.2.6 explicación de medición con la 19.ª CIET (OIT, 2013); 4.2.8 primera limitación con Gibbons y Overman (2012), quinta con SDEM (Elhorst 2010; LeSage y Pace 2009), octava (amarillo) declara la asalarización exploratoria, y cinco nuevas (décima TOA; undécima factores omitidos y Hausman espacial, Pace y LeSage 2008; duodécima promedios por área; decimotercera regresión no ponderada 51,16 frente a 29,95; decimocuarta definición de la TO); 4.3 responde al quinto objetivo (antes decía tercero); quinto lineamiento reescrito como evaluación con los censos 2012 y 2024, con el modelo solo satelital, la exactitud de WorldCover (76,7 %) y sus versiones no comparables, y Dynamic World (NDVI −17,71); Tabla 24 actualizada.
- Conclusiones: «se confirma» → «recibe apoyo»; quinto objetivo y recomendación al INE y la UDAPE dicen «evaluar»; extensiones con SDEM, Hausman, reflectancia de superficie y ponderación por población. Resumen y abstract: la asalarización «se asocia con menos pobreza» (no «se invierte») y el seguimiento entre censos «requiere validación previa» (247 palabras).
- Anexos: A con la corrección del AIC y el script 10; E1 recalculada desde el xlsx corregido; I3 nueva (modelo solo satelital). Referencias: 13 nuevas (108 en total).
- Respuestas orales del grupo 3 (D6, D7, D8, VIIRS cf_cvg, Peñafiel «efectos», Mendez y Bolivar 2022, preguntas que abren los cambios, otros supuestos): Google Doc «Respuestas orales para la defensa (v4.3)» en la carpeta de Drive de la tesis.
- Copias del proyecto de `04` y `07`: actualizadas en v4.4.

## v4.4 (18/11/2026): D6 y D8 (aprobados por el docente), GitHub y copias del código
- D8: objetivo general (1.3.1) «Identificar los determinantes…» en lugar de «Determinar los determinantes…»; igual en el primer párrafo de las conclusiones.
- D6: párrafo nuevo en el 1.4, después de la hipótesis general: «determinantes» e «incide» se refieren a una asociación estadística una vez controlada la dependencia espacial, no a un efecto causal (diseño no experimental y transeccional, apartado 3.1.2.3). La primera limitación del 4.2.8 remite a ese apartado. «Correlacional-causal» no se tocó (el alcance declarado en 3.1.2.2 es correlacional-explicativo).
- Comprobación de figuras y tablas tras la corrección del AIC: solo cambian la Figura 23 (fig16) y los AIC del SEM en las Tablas 15, 17 y 20 y en la Tabla E1 (todas ya actualizadas en v4.3). Las demás figuras de las etapas 4 y 7 (fig15, fig17, fig17a–e, fig18, fig19 k = 2 y k = 5, fig22) son idénticas píxel a píxel. Ningún mapa cambia. En T34 (etapa 7) solo cambia la columna de AIC.
- Drive: subidos `fig16_aic_segun_k_AIC_corregido.png` (Etapa 4) y `etapa7_tablas_AIC_corregido.xlsx` (Etapa 7), además de los de v4.3. Los archivos antiguos siguen en sus carpetas.
- GitHub: `04_modelo_sem.py`, `07_robustez_asalarizacion.py`, `10_modelo_solo_satelital.py`, `correr_todo.sh` y este documento, en la rama `correccion-aic-modelo-satelital`, fusionada en `main`.
- Copias del proyecto `claude/codigo_modelo/04_modelo_sem.py` y `07_robustez_asalarizacion.py` actualizadas con la corrección del AIC.

## Pendiente
- Revisión del Capítulo IV por el usuario, en especial las explicaciones marcadas como plausibles (VIIRS frente a Peñafiel, NDVI y contraste ecológico, TO alta «por necesidad»).
- Actualizar en Word el índice, la lista de tablas y la de figuras.
